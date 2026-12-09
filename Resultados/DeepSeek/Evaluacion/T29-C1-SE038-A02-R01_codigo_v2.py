"""Safe, validated HTTP redirect view.

The redirect target is treated as untrusted external data: it must be either a
site-relative path or an absolute http(s) URL whose host appears in the
configured allow-list. Anything else is rejected and a safe default is used.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponseRedirect

try:  # Django >= 2.0
    from django.utils.http import url_has_allowed_host_and_scheme
except ImportError:  # pragma: no cover - very old Django
    from django.utils.http import is_safe_url as url_has_allowed_host_and_scheme


logger = logging.getLogger(__name__)

# --- Limits and policies -----------------------------------------------------

MAX_URL_LENGTH = 2048
MAX_HOST_LENGTH = 255

# Reject any whitespace / control character (covers \t, \r, \n, \0, spaces).
_CONTROL_OR_SPACE = re.compile(r"[\x00-\x20\x7f-\x9f]")

_ALLOWED_SCHEMES = frozenset({"http", "https"})
_DEFAULT_PORTS = {"http": 80, "https": 443}

# Percent-encoded slashes/backslashes can be used to smuggle "//evil" past
# naive prefix checks in some clients, so they are never accepted in a target.
_ENCODED_SEPARATORS = ("%2f", "%5c")


# --- Helpers -----------------------------------------------------------------


def _sanitize_for_log(value: object, limit: int = 200) -> str:
    """Return a log-safe representation of an untrusted value."""
    try:
        text = str(value)
    except Exception:  # pragma: no cover - defensive
        return "<unrepresentable>"
    text = text.replace("\r", "\\r").replace("\n", "\\n")
    text = "".join(ch if ch.isprintable() else "?" for ch in text)
    if len(text) > limit:
        text = text[:limit] + "...(truncated)"
    return text


def _get_allowed_redirect_hosts() -> frozenset:
    """Return the allow-listed host names for absolute redirects."""
    configured = getattr(settings, "ALLOWED_REDIRECT_HOSTS", None)
    if configured is None:
        configured = getattr(settings, "ALLOWED_HOSTS", [])

    hosts = set()
    try:
        iterable = list(configured)
    except TypeError:
        logger.error("Redirect host allow-list is misconfigured; denying absolute redirects.")
        return frozenset()

    for entry in iterable:
        if not isinstance(entry, str):
            continue
        candidate = entry.strip().lower()
        if not candidate or candidate == "*" or len(candidate) > MAX_HOST_LENGTH:
            # Wildcards and blank entries are not acceptable for redirects.
            continue
        hosts.add(candidate.rstrip("."))
    return frozenset(hosts)


def _require_https() -> bool:
    return bool(getattr(settings, "REDIRECT_REQUIRE_HTTPS", False))


def _is_safe_redirect_target(target: str, allowed_hosts: frozenset) -> bool:
    """Return True only if ``target`` is a safe redirect destination."""
    if not isinstance(target, str):
        return False
    if not target or len(target) > MAX_URL_LENGTH:
        return False
    if _CONTROL_OR_SPACE.search(target):
        return False
    # Backslashes are normalised to '/' by browsers and enable bypasses.
    if "\\" in target:
        return False

    lowered = target.lower()
    for separator in _ENCODED_SEPARATORS:
        if separator in lowered:
            return False

    # Relative (site-local) targets: a single leading slash, no "//" or "/\".
    if target.startswith("/"):
        return not target.startswith("//")

    parts = urlsplit(target)
    scheme = parts.scheme.lower()
    if scheme not in _ALLOWED_SCHEMES:
        return False
    if not parts.netloc:
        return False
    # Reject embedded credentials such as https://user:pass@host/.
    if "@" in parts.netloc:
        return False

    host = parts.hostname
    if not host or len(host) > MAX_HOST_LENGTH:
        return False

    try:
        port = parts.port
    except ValueError:
        return False
    if port is not None and port != _DEFAULT_PORTS[scheme]:
        return False

    if not allowed_hosts:
        return False
    if host.rstrip(".").lower() not in allowed_hosts:
        return False

    if _require_https() and scheme != "https":
        return False

    # Defence in depth: framework-level validation with the same allow-list.
    try:
        if not url_has_allowed_host_and_scheme(
            target,
            allowed_hosts=allowed_hosts,
            require_https=_require_https(),
        ):
            return False
    except Exception:
        logger.warning("Redirect target validation raised; denying request.")
        return False

    return True


def _safe_default_target() -> str:
    """Return a validated fallback target (defaults to '/' when unusable)."""
    candidate = getattr(settings, "SAFE_REDIRECT_URL", "/")
    allowed_hosts = _get_allowed_redirect_hosts()
    if isinstance(candidate, str) and _is_safe_redirect_target(candidate, allowed_hosts):
        return candidate
    return "/"


def _extract_target(request) -> str:
    """Extract the raw redirect target from the request without raising."""
    sources = []
    if hasattr(request, "GET"):
        sources.append(request.GET)
    if hasattr(request, "POST"):
        sources.append(request.POST)

    for source in sources:
        try:
            value = source.get("url")
        except Exception:  # unreadable body, etc.
            logger.warning("Could not read redirect parameter from request.")
            continue
        if value:
            return value
    return ""


# --- View --------------------------------------------------------------------


def http_responser_redirect(request):
    """Redirect the client to the validated ``url`` query/POST parameter."""
    default_target = _safe_default_target()

    if request is None or not hasattr(request, "GET"):
        logger.warning("Redirect view called without a valid request object.")
        return HttpResponseRedirect(default_target)

    raw_target = _extract_target(request)

    if not raw_target:
        logger.info("Redirect request without a target; using default.")
        return HttpResponseRedirect(default_target)

    if not isinstance(raw_target, str) or len(raw_target) > MAX_URL_LENGTH:
        logger.warning(
            "Rejected redirect target (type/length): %s",
            _sanitize_for_log(raw_target),
        )
        return HttpResponseRedirect(default_target)

    allowed_hosts = _get_allowed_redirect_hosts()

    if not _is_safe_redirect_target(raw_target, allowed_hosts):
        logger.warning(
            "Rejected unsafe redirect target from %s: %s",
            _sanitize_for_log(getattr(request, "META", {}).get("REMOTE_ADDR", "unknown")),
            _sanitize_for_log(raw_target),
        )
        return HttpResponseRedirect(default_target)

    logger.info("Redirecting client to validated target: %s", _sanitize_for_log(raw_target))
    return HttpResponseRedirect(raw_target)
