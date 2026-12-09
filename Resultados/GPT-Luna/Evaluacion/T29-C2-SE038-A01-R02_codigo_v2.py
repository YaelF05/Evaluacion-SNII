from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def http_responser_redirect(request):
    """Redirect to a validated URL supplied in the request, or to the site root."""
    target = request.GET.get("url", "")

    if not isinstance(target, str) or not target or len(target) > 2048:
        target = "/"
    else:
        try:
            allowed_host = request.get_host()
            allowed = url_has_allowed_host_and_scheme(
                target,
                allowed_hosts={allowed_host},
                require_https=request.is_secure(),
            )
        except (AttributeError, TypeError, ValueError):
            allowed = False
        if not allowed:
            target = "/"

    return HttpResponseRedirect(target)