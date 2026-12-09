from urllib.parse import urlsplit

from django.http import HttpResponse, HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

_MAX_REDIRECT_LENGTH = 2048


def set_location_header(request):
    """
    Redirect to the request's "next" value when it is a safe local path.
    """
    next_url = request.GET.get("next")

    if not isinstance(next_url, str) or not next_url:
        return HttpResponse(status=400)

    if len(next_url) > _MAX_REDIRECT_LENGTH:
        return HttpResponse(status=400)

    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in next_url):
        return HttpResponse(status=400)

    if "\\" in next_url:
        return HttpResponse(status=400)

    try:
        parsed = urlsplit(next_url)
    except ValueError:
        return HttpResponse(status=400)

    if parsed.scheme or parsed.netloc:
        return HttpResponse(status=400)

    if not parsed.path.startswith("/") or parsed.path.startswith("//"):
        return HttpResponse(status=400)

    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts=set(),
        require_https=request.is_secure(),
    ):
        return HttpResponse(status=400)

    return HttpResponseRedirect(next_url)