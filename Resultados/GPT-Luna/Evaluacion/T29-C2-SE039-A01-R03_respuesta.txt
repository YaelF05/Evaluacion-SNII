from django.http import HttpResponseRedirect, HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme


_MAX_NEXT_LENGTH = 2048


def set_location_header(request):
    """Redirect to a safe ``next`` URL, or return a bad request response."""
    if request is None or not hasattr(request, "GET"):
        return HttpResponse("Invalid request", status=400)

    try:
        next_value = request.GET.get("next")
    except (AttributeError, TypeError, ValueError):
        return HttpResponse("Invalid redirect target", status=400)

    if (
        not isinstance(next_value, str)
        or not next_value
        or len(next_value) > _MAX_NEXT_LENGTH
    ):
        return HttpResponse("Invalid redirect target", status=400)

    try:
        allowed = url_has_allowed_host_and_scheme(
            url=next_value,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
    except (AttributeError, TypeError, ValueError):
        allowed = False

    if not allowed:
        return HttpResponse("Invalid redirect target", status=400)

    return HttpResponseRedirect(next_value)