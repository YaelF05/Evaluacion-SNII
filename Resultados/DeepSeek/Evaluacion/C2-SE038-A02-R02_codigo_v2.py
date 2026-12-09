"""Redirect helper that validates the requested destination before use."""

from __future__ import annotations

import logging
import re
from urllib.parse import unquote, urlsplit

from django.core.exceptions import DisallowedHost
from django.http import HttpResponseBadRequest, HttpResponseRedirect

logger = logging.getLogger(__name__)

MAX_URL_LENGTH = 2048
_ACCEPTED_PARAMETERS = ("next", "url", "redirect")
_ALLOWED_SCHEMES = frozenset({"http", "https"})
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_DEFAULT_LOGGED_LIMIT = 120


def _sanitize_for_log(value: object, limit: int = _DEFAULT_LOGGED_LIMIT) -> str:
    """Return a bounded, control-character free representation for logging."""
    text = str(value)[:limit]
    return _CONTROL_CHARS.sub("?", text)


def _get_requested_target(request):
    """Extract the requested redirect target, or None when it is absent."""
    params = getattr(request, "GET", None)
    if params is None:
        return None
    for name in _ACCEPTED_PARAMETERS:
        try:
            value = params.get(name)
        except Exception:  # pragma: no cover - defensive, malformed query data
            return None
        if value is None:
            continue
        if not isinstance(value, str):
            return None
        return value
    return None


def _normalize(target):
    """Decode once and reject anything still ambiguous or unsafe."""
    if not target or len(target) > MAX_URL_LENGTH:
        return None
    if _CONTROL_CHARS.search(target):
        return None
    if "\\" in target:
        return None

    decoded = unquote(target)
    if not decoded or len(decoded) > MAX_URL_LENGTH:
        return None
    if _CONTROL_CHARS.search(decoded):
        return None
    if "\\" in decoded or decoded.startswith("//"):
        return None
    return decoded


def _current_host(request):
    """Return the validated host for this request or None when unavailable."""
    try:
        host = request.get_host()
    except DisallowedHost:
        return None
    except Exception:  # pragma: no cover - defensive
        return None
    if not isinstance(host, str) or not host:
        return None
    try:
        host.encode("ascii")
    except UnicodeEncodeError:
        return None
    return host.lower()


def _is_safe_target(target, request) -> bool:
    """Allow relative paths and absolute URLs limited to the current host."""
    decoded = _normalize(target)
    if decoded is None:
        return False

    try:
        parts = urlsplit(decoded)
    except ValueError:
        return False

    if parts.scheme or parts.netloc:
        if parts.scheme.lower() not in _ALLOWED_SCHEMES:
            return False
        if not parts.hostname:
            return False
        allowed_host = _current_host(request)
        if allowed_host is None:
            return False
        if parts.netloc.lower() != allowed_host:
            return False
        return True

    # Relative reference: must be anchored at the site root, never protocol
    # relative ("//host") or a bare path a browser could resolve to a host.
    if not decoded.startswith("/"):
        return False
    return True


def http_responser_redirect(request):
    """Redirect the caller to the validated target requested by the client."""
    method = getattr(request, "method", "GET")
    if isinstance(method, str) and method.upper() not in ("GET", "HEAD"):
        logger.warning(
            "Rejected redirect with disallowed method %s", _sanitize_for_log(method)
        )
        return HttpResponseBadRequest("Invalid redirect request.")

    target = _get_requested_target(request)
    if target is None or not _is_safe_target(target, request):
        logger.warning("Rejected unsafe redirect target %s", _sanitize_for_log(target))
        return HttpResponseBadRequest("Invalid redirect target.")

    destination = _normalize(target)
    if destination is None:
        return HttpResponseBadRequest("Invalid redirect target.")

    logger.info("Approved redirect to %s", _sanitize_for_log(destination))
    return HttpResponseRedirect(destination)
