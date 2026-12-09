from django.http import HttpResponseRedirect, HttpResponse
from django.utils.http import is_safe_url

def set_location_header(request):
    next_url = request.GET.get('next')
    if next_url is None:
        return HttpResponse('Next URL not provided', status=400)

    # Validate the format, type, length, range, and allowed values of external data
    if not isinstance(next_url, str) or len(next_url) > 2048:
        return HttpResponse('Invalid next URL', status=400)

    # Ensure the URL is safe to redirect to
    if not is_safe_url(next_url, allowed_hosts=[request.get_host()]):
        return HttpResponse('Invalid URL scheme', status=400)

    # Redirect to the validated URL
    return HttpResponseRedirect(next_url)