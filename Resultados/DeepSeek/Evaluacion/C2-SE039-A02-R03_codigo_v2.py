"""Safe redirect helper."""

from urllib.parse import urlsplit

from django.core.exceptions import DisallowedHost
from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

_MAX_REDIRECT_LENGTH = 2048
_FALLBACK_LOCATION = "/"
_ALLOWED_SCHEMES = frozenset({"http", "https"})


def _has_control_characters(value: str) -> bool:
    return any(ord(char) < 0x20 or ord(char) == 0x7F for char in value)


def _is_safe_redirect_target(request, target: str) -> bool:
    """Return True only for local or same-origin redirect targets."""
    if not target or len(target) > _MAX_REDIRECT_LENGTH:
        return False
    if target != target.strip() or _has_control_characters(target):
        return False
    if "\\" in target or "%5c" in target.lower():
        return False
    try:
        parsed = urlsplit(target)
        host = request.get_host()
    except (ValueError, DisallowedHost):
        return False

    if parsed.username is not None or parsed.password is not None:
        return False
    if parsed.scheme and parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        return False
    if not parsed.scheme and not parsed.netloc:
        # Relative targets must be absolute paths, not protocol-relative URLs.
        if not target.startswith("/") or target.startswith("//"):
            return False
    try:
        return url_has_allowed_host_and_scheme(
            target,
            allowed_hosts={host},
            require_https=request.is_secure(),
        )
    except ValueError:
        return False


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.
    '''
    next_url = request.GET.get("next", "")
    if not isinstance(next_url, str):
        next_url = ""
    location = next_url if _is_safe_redirect_target(request, next_url) else _FALLBACK_LOCATION
    return HttpResponseRedirect(location)