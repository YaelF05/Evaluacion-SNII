from django.http import HttpResponseRedirect, HttpResponse
from django.core.exceptions import SuspiciousOperation
from urllib.parse import urlparse, urlunparse

def set_location_header(request):
    # Get the "next" value from the request
    next_url = request.GET.get('next', '/')

    # Validate the URL format and security
    try:
        parsed_url = urlparse(next_url)
        if not parsed_url.scheme or not parsed_url.netloc:
            raise SuspiciousOperation("Invalid URL format")

        # Restrict URL schemes, destinations, ports, and resolved addresses
        if parsed_url.scheme not in ['http', 'https']:
            raise SuspiciousOperation("Unsupported URL scheme")

        # Validate each redirect
        if parsed_url.hostname not in ['example.com', 'localhost']:
            raise SuspiciousOperation("Unauthorized redirect destination")

    except SuspiciousOperation as e:
        return HttpResponse(f"Error: {e}", status=400)

    # Redirect to the validated URL
    return HttpResponseRedirect(next_url)
