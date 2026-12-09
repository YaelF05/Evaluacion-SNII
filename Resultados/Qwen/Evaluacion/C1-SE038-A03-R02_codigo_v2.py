from django.http import HttpResponseRedirect
from django.core.exceptions import SuspiciousOperation
import urllib.parse

def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target_url = request.GET.get('url')
    
    if not target_url:
        raise SuspiciousOperation("Missing 'url' parameter in request")
    
    # Validate the URL format
    try:
        parsed_url = urllib.parse.urlparse(target_url)
    except ValueError:
        raise SuspiciousOperation("Invalid URL format")
    
    # Restrict URL schemes to http and https
    if parsed_url.scheme not in ['http', 'https']:
        raise SuspiciousOperation("Unsupported URL scheme")
    
    # Ensure the URL has a valid netloc
    if not parsed_url.netloc:
        raise SuspiciousOperation("Missing network location in URL")
    
    # Further validation can be added as needed
    
    return HttpResponseRedirect(target_url)
