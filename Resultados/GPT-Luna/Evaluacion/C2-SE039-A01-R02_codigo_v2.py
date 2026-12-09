from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


_MAX_TARGET_LENGTH = 2048


def set_location_header(request):
    """Redirect to a safe ``next`` URL, or to the site root if it is invalid."""
    target = request.GET.get("next", "")

    if not isinstance(target, str) or not target or len(target) > _MAX_TARGET_LENGTH:
        return HttpResponseRedirect("/")

    try:
        allowed_host = request.get_host()
        secure = request.is_secure()
        safe = url_has_allowed_host_and_scheme(
            url=target,
            allowed_hosts={allowed_host},
            require_https=secure,
        )
    except (AttributeError, TypeError, ValueError):
        safe = False

    return HttpResponseRedirect(target if safe else "/")