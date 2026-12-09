from django.http import HttpResponseRedirect
from django.core.exceptions import SuspiciousOperation
from django.utils.http import url_has_allowed_host_and_scheme


def http_responser_redirect(request):
    """Redirect to a same-host URL supplied in the request, or to the site root."""
    target = request.GET.get("url", "")

    if not isinstance(target, str) or not target or len(target) > 2048:
        return HttpResponseRedirect("/")

    try:
        allowed_host = request.get_host()
        is_safe = url_has_allowed_host_and_scheme(
            target,
            allowed_hosts={allowed_host},
            require_https=request.is_secure(),
        )
    except (SuspiciousOperation, ValueError, AttributeError):
        is_safe = False

    return HttpResponseRedirect(target if is_safe else "/")