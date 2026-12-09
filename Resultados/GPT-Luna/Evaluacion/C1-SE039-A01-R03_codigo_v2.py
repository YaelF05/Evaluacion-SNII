from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def set_location_header(request):
    """Redirect to a safe ``next`` URL, falling back to the site root."""
    next_url = request.GET.get("next")
    if not isinstance(next_url, str) or len(next_url) > 2048:
        next_url = "/"

    try:
        allowed_hosts = {request.get_host()}
        if not url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts=allowed_hosts,
            require_https=request.is_secure(),
        ):
            next_url = "/"
    except (AttributeError, TypeError, ValueError):
        next_url = "/"

    return HttpResponseRedirect(next_url)