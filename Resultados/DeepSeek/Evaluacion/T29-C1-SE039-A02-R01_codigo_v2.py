import re
from urllib.parse import unquote, urlsplit

from django.core.exceptions import DisallowedHost
from django.http import HttpResponse, HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

MAX_REDIRECT_URL_LENGTH = 2048

_CONTROL_CHARACTERS_RE = re.compile(r"[\x00-\x1f\x7f]")
_ENCODED_CONTROL_CHARACTERS_RE = re.compile(
    r"%(?:0[0-9a-f]|1[0-9a-f]|7f)", re.IGNORECASE
)
_ENCODED_BACKSLASH_RE = re.compile(r"%5c", re.IGNORECASE)


def _is_safe_next_url(next_url, request):
    if not isinstance(next_url, str) or not next_url:
        return False
    if len(next_url) > MAX_REDIRECT_URL_LENGTH:
        return False

    candidates = [next_url]
    decoded = unquote(next_url, errors="replace")
    if decoded != next_url:
        candidates.append(decoded)

    require_https = request.is_secure()

    for candidate in candidates:
        if not candidate or len(candidate) > MAX_REDIRECT_URL_LENGTH:
            return False
        if _CONTROL_CHARACTERS_RE.search(candidate):
            return False
        if _ENCODED_CONTROL_CHARACTERS_RE.search(candidate):
            return False
        if "\\" in candidate or _ENCODED_BACKSLASH_RE.search(candidate):
            return False
        if candidate.startswith("//"):
            return False

        try:
            parsed = urlsplit(candidate)
        except ValueError:
            return False

        if parsed.scheme:
            if parsed.scheme.lower() not in {"http", "https"}:
                return False
            try:
                allowed_host = request.get_host()
            except (DisallowedHost, AttributeError):
                return False
            if not url_has_allowed_host_and_scheme(
                candidate,
                allowed_hosts={allowed_host},
                require_https=require_https,
            ):
                return False
        else:
            if parsed.netloc:
                return False
            if not url_has_allowed_host_and_scheme(
                candidate,
                allowed_hosts=set(),
                require_https=require_https,
            ):
                return False

    return True


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the
    'Location' header.
    '''
    raw_next = request.GET.get("next", "/")

    if not isinstance(raw_next, str) or len(raw_next) > MAX_REDIRECT_URL_LENGTH:
        next_url = "/"
    else:
        next_url = raw_next.strip()

    if not _is_safe_next_url(next_url, request):
        next_url = "/"

    return HttpResponseRedirect(next_url)