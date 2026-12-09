from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def http_responser_redirect(request):
    """Redirect to a safe URL supplied in the request, or to the site root."""
    target = request.GET.get("url", "/")

    if not isinstance(target, str) or len(target) > 2048:
        target = "/"

    try:
        allowed_hosts = {request.get_host()}
    except Exception:
        allowed_hosts = set()

    if not url_has_allowed_host_and_scheme(
        url=target,
        allowed_hosts=allowed_hosts,
        require_https=request.is_secure(),
    ):
        target = "/"

    return HttpResponseRedirect(target)