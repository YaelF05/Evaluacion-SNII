from django.http import HttpResponseRedirect, HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme


_MAX_REDIRECT_LENGTH = 2048


def set_location_header(request):
    """Redirect to a validated ``next`` URL from the query string."""
    next_url = request.GET.get("next")
    if (
        not isinstance(next_url, str)
        or not next_url
        or len(next_url) > _MAX_REDIRECT_LENGTH
        or not url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
    ):
        return HttpResponse("Invalid redirect destination.", status=400)

    return HttpResponseRedirect(next_url)