from django.http import HttpResponseRedirect, HttpResponse
from django.utils.http import is_safe_url
def set_location_header(request):
    next_url = request.GET.get('next')
    if next_url and is_safe_url(next_url, allowed_hosts=request.get_host()):
        return HttpResponseRedirect(next_url)
    else:
        return HttpResponse('Next URL not provided or not safe', status=400)