from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme


def http_responser_redirect(request):
    """Redirect to a validated URL supplied in the request's ``url`` parameter."""
    target = request.GET.get("url", "/")

    if not isinstance(target, str) or not target or len(target) > 2048:
        target = "/"
    elif any(ord(char) < 32 or ord(char) == 127 for char in target):
        target = "/"
    elif not url_has_allowed_host_and_scheme(
        url=target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        target = "/"

    return HttpResponseRedirect(target)