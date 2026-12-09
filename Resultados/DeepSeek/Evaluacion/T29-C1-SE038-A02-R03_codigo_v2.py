from __future__ import annotations

from urllib.parse import urlsplit

from django.core.exceptions import DisallowedHost
from django.http import HttpResponseBadRequest, HttpResponseRedirect

_MAX_REDIRECT_URL_LENGTH = 2048
_REDIRECT_PARAMETER_NAMES = ("url", "next", "target", "redirect_url")
_ALLOWED_SCHEMES = frozenset({"http", "https"})
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _has_unsafe_url_characters(value: str) -> bool:
    for char in value:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            return True
        if char.isspace() or char == "\\":
            return True
    return False


def _split_host(host: str) -> tuple[str | None, int | None]:
    try:
        parsed = urlsplit(f"//{host}")
    except ValueError:
        return None, None

    if parsed.username is not None or parsed.password is not None:
        return None, None
    if parsed.hostname is None:
        return None, None

    try:
        port = parsed.port
    except ValueError:
        return None, None

    return parsed.hostname.rstrip(".").lower(), port


def _get_redirect_target(request):
    params = getattr(request, "GET", None)
    if params is None:
        return None

    target = None
    for name in _REDIRECT_PARAMETER_NAMES:
        if name not in params:
            continue

        getlist = getattr(params, "getlist", None)
        if callable(getlist):
            values = getlist(name)
            if len(values) != 1:
                return None
            target = values[0]
        else:
            target = params.get(name)
        break

    if not isinstance(target, str):
        return None
    if not target or len(target) > _MAX_REDIRECT_URL_LENGTH:
        return None
    if _has_unsafe_url_characters(target):
        return None

    return target


def _is_safe_redirect(request, target: str) -> bool:
    if target.startswith("/"):
        return not target.startswith("//")

    try:
        parsed = urlsplit(target)
    except ValueError:
        return False

    scheme = parsed.scheme.lower()
    if scheme not in _ALLOWED_SCHEMES:
        return False
    if not parsed.netloc or parsed.hostname is None:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False

    get_host = getattr(request, "get_host", None)
    if not callable(get_host):
        return False

    try:
        request_host = get_host()
    except DisallowedHost:
        return False
    except Exception:
        return False

    request_hostname, request_port = _split_host(request_host)
    if request_hostname is None:
        return False

    target_hostname = parsed.hostname.rstrip(".").lower()
    if target_hostname != request_hostname:
        return False

    try:
        target_port = parsed.port
    except ValueError:
        return False

    if request_port is None:
        if target_port is not None and target_port != _DEFAULT_PORTS[scheme]:
            return False
    else:
        if target_port is None:
            if request_port != _DEFAULT_PORTS[scheme]:
                return False
        elif target_port != request_port:
            return False

    is_secure = getattr(request, "is_secure", None)
    if callable(is_secure):
        try:
            if bool(is_secure()) and scheme != "https":
                return False
        except Exception:
            return False

    return True


def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target = _get_redirect_target(request)
    if target is None or not _is_safe_redirect(request, target):
        return HttpResponseBadRequest("Invalid redirect target.")

    return HttpResponseRedirect(target)