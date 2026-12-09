from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def set_location_header(request):
    """Redirect to the request's ``next`` value when it is safe."""
    destination = request.GET.get("next", "")

    if not isinstance(destination, str) or len(destination) > 2048:
        destination = ""

    try:
        allowed_host = request.get_host()
        is_safe = bool(destination) and url_has_allowed_host_and_scheme(
            destination,
            allowed_hosts={allowed_host},
            require_https=request.is_secure(),
        )
    except (AttributeError, TypeError, ValueError):
        is_safe = False

    return HttpResponseRedirect(destination if is_safe else "/")