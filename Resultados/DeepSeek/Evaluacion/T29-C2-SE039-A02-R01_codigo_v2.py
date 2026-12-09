import logging
from urllib.parse import urlsplit

from django.core.exceptions import DisallowedHost
from django.http import HttpResponseBadRequest, HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

logger = logging.getLogger(__name__)

_MAX_REDIRECT_LENGTH = 2048


def _is_safe_redirect_target(request, target):
    if not isinstance(target, str):
        return False
    if not target or len(target) > _MAX_REDIRECT_LENGTH:
        return False

    # Restrict the Location header to printable ASCII and reject characters
    # that could be used for header injection or URL parser confusion.
    if any(ord(ch) < 0x21 or ord(ch) > 0x7E for ch in target):
        return False
    if "\\" in target:
        return False
    if target.startswith("//"):
        return False

    lowered = target.lower()
    if any(bad in lowered for bad in ("%0d", "%0a", "%00", "%5c")):
        return False

    try:
        parsed = urlsplit(target)
    except ValueError:
        return False

    scheme = parsed.scheme.lower()
    if scheme and scheme not in {"http", "https"}:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    try:
        parsed.port
    except ValueError:
        return False

    if scheme and not parsed.netloc:
        return False
    if not scheme:
        if parsed.netloc or not target.startswith("/"):
            return False

    try:
        request_host = request.get_host().lower()
    except (DisallowedHost, ValueError):
        return False
    if not request_host:
        return False

    if parsed.netloc and parsed.netloc.lower().rstrip(":") != request_host.rstrip(":"):
        return False

    return url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request_host},
        require_https=request.is_secure(),
    )


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.
    '''
    raw_target = request.GET.get("next")

    if raw_target is None or raw_target == "":
        target = "/"
    else:
        if not isinstance(raw_target, str):
            logger.warning("Rejected redirect target with invalid type")
            return HttpResponseBadRequest("Invalid redirect target.")

        target = raw_target.strip()
        if not _is_safe_redirect_target(request, target):
            logger.warning("Rejected unsafe redirect target")
            return HttpResponseBadRequest("Invalid redirect target.")

    return HttpResponseRedirect(target)