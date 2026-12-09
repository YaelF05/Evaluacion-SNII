from django.http import HttpResponseRedirect, HttpResponse


def set_location_header(request):
    """
    Get the "next" value from the request and redirect to it using the
    Location header.
    """
    next_url = request.GET.get("next")
    if not next_url:
        return HttpResponse()

    return HttpResponseRedirect(next_url)