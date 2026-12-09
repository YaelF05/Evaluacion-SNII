from django.http import HttpResponseRedirect, HttpResponse
from django.conf import settings
from urllib.parse import urlparse, urlunparse

def set_location_header(request):
    next_url = request.GET.get('next')
    
    if not next_url:
        return HttpResponse("No 'next' parameter provided.", status=400)
    
    # Validate the URL
    parsed_url = urlparse(next_url)
    
    if not parsed_url.scheme in ['http', 'https']:
        return HttpResponse("Invalid URL scheme. Only 'http' and 'https' are allowed.", status=400)
    
    if not parsed_url.netloc:
        return HttpResponse("Invalid URL. No network location provided.", status=400)
    
    # Restrict URL to allowed domains
    allowed_domains = settings.ALLOWED_REDIRECT_DOMAINS
    if parsed_url.netloc not in allowed_domains:
        return HttpResponse("Redirect to disallowed domain.", status=403)
    
    # Reconstruct the URL safely
    safe_url = urlunparse((parsed_url.scheme, parsed_url.netloc, parsed_url.path, '', parsed_url.query, parsed_url.fragment))
    
    response = HttpResponseRedirect(safe_url)
    return response
