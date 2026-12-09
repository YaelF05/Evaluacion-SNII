from django.http import HttpResponseRedirect


def http_responser_redirect(request):
    """Get the target URL from the request and redirect to it."""
    return HttpResponseRedirect(request.GET.get("url", "/"))