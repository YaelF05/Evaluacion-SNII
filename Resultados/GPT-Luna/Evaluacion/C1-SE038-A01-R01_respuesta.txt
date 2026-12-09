from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def http_responser_redirect(request):
    """Redirect to a validated URL supplied in the request's ``url`` query parameter."""
    target = request.GET.get("url", "")
    if not isinstance(target, str) or not target or len(target) > 2048:
        return HttpResponseRedirect("/")

    try:
        allowed_host = request.get_host()
    except Exception:
        return HttpResponseRedirect("/")

    if not url_has_allowed_host_and_scheme(target, allowed_hosts={allowed_host}):
        return HttpResponseRedirect("/")

    return HttpResponseRedirect(target)