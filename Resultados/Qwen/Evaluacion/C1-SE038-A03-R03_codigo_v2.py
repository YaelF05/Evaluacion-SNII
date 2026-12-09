from django.http import HttpResponseRedirect
from django.core.exceptions import SuspiciousOperation
from urllib.parse import urlparse

def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target_url = request.GET.get('url')

    if not target_url:
        raise SuspiciousOperation("No target URL provided")

    # Validate the URL format
    parsed_url = urlparse(target_url)
    if not parsed_url.scheme or not parsed_url.netloc:
        raise SuspiciousOperation("Invalid URL format")

    # Restrict URL schemes and destinations
    allowed_schemes = ['http', 'https']
    if parsed_url.scheme not in allowed_schemes:
        raise SuspiciousOperation("Disallowed URL scheme")

    # Redirect to the target URL
    return HttpResponseRedirect(target_url)
