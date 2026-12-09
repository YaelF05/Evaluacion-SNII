from django.http import HttpResponseRedirect, HttpResponse
def set_location_header(request):
    next_url = request.GET.get('next')
    if not next_url:
        return HttpResponse('Next URL not provided', status=400)

    from django.utils.http import is_safe_url
    if not is_safe_url(next_url, allowed_hosts=request.get_host()):
        return HttpResponse('Invalid URL', status=400)

    return HttpResponseRedirect(next_url)