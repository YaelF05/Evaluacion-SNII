from django.http import HttpResponseRedirect, HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme

# Bound on the accepted redirect target length.
MAX_REDIRECT_LENGTH = 2048


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.

    Only targets that resolve to the current host (or relative paths) are allowed,
    so the view cannot be abused as an open redirect.
    '''
    next_url = request.GET.get("next") or request.POST.get("next")

    # Validate type / presence / size of the external value.
    if not isinstance(next_url, str) or not next_url:
        return HttpResponse("Missing or invalid redirect target.", status=400)
    if len(next_url) > MAX_REDIRECT_LENGTH:
        return HttpResponse("Invalid redirect target.", status=400)

    # Reject control characters that could break the header or smuggle a new URL.
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in next_url):
        return HttpResponse("Invalid redirect target.", status=400)

    try:
        host = request.get_host()
    except Exception:
        return HttpResponse("Invalid redirect target.", status=400)

    # Block absolute URLs to other hosts, protocol-relative URLs, and
    # scheme/backslash tricks. Relative paths are permitted.
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={host},
        require_https=request.is_secure(),
    ):
        return HttpResponse("Invalid redirect target.", status=400)

    return HttpResponseRedirect(next_url)