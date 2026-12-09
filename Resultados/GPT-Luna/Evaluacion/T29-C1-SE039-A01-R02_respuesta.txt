from django.core.exceptions import DisallowedHost
from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def set_location_header(request):
    """Redirect to the requested next URL only when it is safe for this host."""
    next_url = request.GET.get("next", "")

    if not isinstance(next_url, str) or not next_url or len(next_url) > 2048:
        return HttpResponseRedirect("/")

    try:
        allowed_hosts = {request.get_host()}
    except DisallowedHost:
        return HttpResponseRedirect("/")

    if url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts=allowed_hosts,
        require_https=request.is_secure(),
    ):
        return HttpResponseRedirect(next_url)

    return HttpResponseRedirect("/")