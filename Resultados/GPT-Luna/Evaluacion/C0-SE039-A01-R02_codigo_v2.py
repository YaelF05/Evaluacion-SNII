from django.http import HttpResponseRedirect, HttpResponse


def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.
    '''
    next_url = request.GET.get("next") or request.POST.get("next")
    if not next_url:
        return HttpResponse(status=400)
    return HttpResponseRedirect(next_url)