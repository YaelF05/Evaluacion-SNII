"""Safe redirect helper.

The redirect target is supplied by the client, so it is treated as untrusted
input: only same-host or path-relative destinations are accepted, which
prevents open-redirect and response-splitting abuse.
"""

from __future__ import annotations

import logging
from urllib.parse import urlsplit

from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

logger = logging.getLogger(__name__)

MAX_TARGET_LENGTH = 2048
DEFAULT_REDIRECT = "/"
TARGET_PARAMS = ("next", "url", "redirect", "redirect_to")
ALLOWED_SCHEMES = ("http", "https")


def _allowed_hosts(request):
    """Return the set of hosts that may be used in an absolute target."""
    getter = getattr(request, "get_host", None)
    if not callable(getter):
        return set()
    try:
        host = getter()
    except Exception:  # DisallowedHost or invalid Host header
        logger.warning("Rejected redirect target: invalid host header")
        return set()
    if isinstance(host, str) and host:
        return {host.lower()}
    return set()


def _is_secure(request):
    checker = getattr(request, "is_secure", None)
    if not callable(checker):
        return True
    try:
        return bool(checker())
    except Exception:
        return True


def _extract_raw_target(request):
    """Return the first non-empty string target parameter, else None."""
    params = getattr(request, "GET", None)
    getter = getattr(params, "get", None)
    if not callable(getter):
        return None
    for name in TARGET_PARAMS:
        candidate = getter(name, "")
        if isinstance(candidate, str) and candidate.strip():
            return candidate
    return None


def _validate_target(request):
    """Validate the requested target and return a safe redirect location."""
    raw = _extract_raw_target(request)
    if raw is None:
        return DEFAULT_REDIRECT

    if len(raw) > MAX_TARGET_LENGTH:
        logger.warning("Rejected redirect target: exceeds length limit")
        return DEFAULT_REDIRECT

    # Reject characters that could break or split the response headers.
    if any(ch in raw for ch in ("\r", "\n", "\x00")):
        logger.warning("Rejected redirect target: control character")
        return DEFAULT_REDIRECT

    target = raw.strip()
    if not target:
        return DEFAULT_REDIRECT

    # Block protocol-relative and backslash-based authority tricks.
    lowered = target.lower()
    if (
        lowered.startswith("//")
        or lowered.startswith("/\\")
        or lowered.startswith("\\")
    ):
        logger.warning("Rejected redirect target: protocol-relative form")
        return DEFAULT_REDIRECT

    try:
        parts = urlsplit(target)
    except ValueError:
        logger.warning("Rejected redirect target: malformed URL")
        return DEFAULT_REDIRECT

    if parts.scheme and parts.scheme.lower() not in ALLOWED_SCHEMES:
        logger.warning("Rejected redirect target: disallowed scheme")
        return DEFAULT_REDIRECT

    allowed_hosts = _allowed_hosts(request)
    if not allowed_hosts:
        logger.warning("Rejected redirect target: no trusted host available")
        return DEFAULT_REDIRECT

    if not url_has_allowed_host_and_scheme(
        url=target,
        allowed_hosts=allowed_hosts,
        require_https=_is_secure(request),
    ):
        logger.warning("Rejected redirect target: host not allowed")
        return DEFAULT_REDIRECT

    # Fail closed if a host was supplied that we did not explicitly allow.
    if parts.netloc and parts.netloc.lower() not in allowed_hosts:
        logger.warning("Rejected redirect target: unexpected host")
        return DEFAULT_REDIRECT

    return target


def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target = _validate_target(request)
    response = HttpResponseRedirect(target)
    response["Cache-Control"] = "no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
