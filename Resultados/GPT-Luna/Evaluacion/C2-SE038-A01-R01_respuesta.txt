from django.http import HttpResponseRedirect


def http_responser_redirect(request):
    """Redirect to a validated local URL supplied as the ``next`` parameter."""
    from django.utils.http import url_has_allowed_host_and_scheme

    target = request.GET.get("next") or request.POST.get("next")
    if not isinstance(target, str) or not target or len(target) > 2048:
        target = "/"

    if any(ord(char) < 32 or ord(char) == 127 for char in target):
        target = "/"
    elif not target.startswith("/") or target.startswith("//"):
        target = "/"
    elif not url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        target = "/"

    return HttpResponseRedirect(target)