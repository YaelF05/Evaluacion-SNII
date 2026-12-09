from django.http import HttpResponseRedirect, HttpResponse
from django.core.exceptions import SuspiciousOperation
import urllib.parse

def set_location_header(request):
    '''
    Get the "next" value from the request and redirect it to it using the 'Location' header.
    '''
    next_url = request.GET.get('next')
    
    if not next_url:
        return HttpResponse("No 'next' parameter provided", status=400)
    
    # Validate the URL format and scheme
    try:
        parsed_url = urllib.parse.urlparse(next_url)
        if parsed_url.scheme not in ['http', 'https']:
            raise SuspiciousOperation("Invalid URL scheme")
        if parsed_url.netloc not in ['example.com', 'www.example.com']:
            raise SuspiciousOperation("Invalid URL domain")
    except ValueError:
        return HttpResponse("Invalid URL format", status=400)
    
    # Redirect to the validated URL
    return HttpResponseRedirect(next_url)
