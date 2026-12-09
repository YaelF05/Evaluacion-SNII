import logging

from django.http import HttpResponse, HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

logger = logging.getLogger(__name__)

MAX_NEXT_LENGTH = 2048
_FORBIDDEN_CHARS = ("\r", "\n", "\x00")


def _sanitize_next(raw_value):
    """Return a bounded, header-safe candidate target or None."""
    if not isinstance(raw_value, str):
        return None
    if len(raw_value) > MAX_NEXT_LENGTH:
        return None
    candidate = raw_value.strip()
    if not candidate or len(candidate) > MAX_NEXT_LENGTH:
        return None
    if any(char in candidate for char in _FORBIDDEN_CHARS):
        return None
    return candidate


def _is_safe_local_target(candidate):
    """Reject protocol-relative and backslash-obfuscated targets."""
    normalized = candidate.replace("\\", "/")
    if normalized.startswith("//") or normalized.startswith("/\\"):
        return False
    return not normalized.startswith("///")


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.
    '''
    try:
        raw_next = request.GET.get("next", "")
    except (AttributeError, TypeError):
        raw_next = ""

    candidate = _sanitize_next(raw_next)
    if candidate is None:
        logger.warning("Redirect rejected: missing or malformed 'next' parameter")
        return HttpResponse(status=400)

    if not _is_safe_local_target(candidate):
        logger.warning("Redirect rejected: unsafe 'next' target")
        return HttpResponse(status=400)

    allowed_hosts = set()
    try:
        host = request.get_host()
    except Exception:
        host = None
    if host and len(host) <= 255:
        allowed_hosts.add(host)

    try:
        require_https = bool(request.is_secure())
    except Exception:
        require_https = True

    try:
        is_allowed = url_has_allowed_host_and_scheme(
            candidate,
            allowed_hosts=allowed_hosts,
            require_https=require_https,
        )
    except (ValueError, TypeError):
        is_allowed = False

    if not is_allowed:
        logger.warning("Redirect rejected: 'next' target is not an allowed host")
        return HttpResponse(status=400)

    try:
        return HttpResponseRedirect(candidate)
    except Exception:
        logger.warning("Redirect rejected: invalid redirect target")
        return HttpResponse(status=400)
