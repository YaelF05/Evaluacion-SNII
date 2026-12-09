from django.http import HttpResponseRedirect, HttpResponseBadRequest
from django.core.exceptions import SuspiciousOperation
from django.utils.http import is_safe_url
import urllib.parse

def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target_url = request.GET.get('url')
    if not target_url:
        return HttpResponseBadRequest('URL parameter is missing')
    
    try:
        parsed_url = urllib.parse.urlparse(target_url)
        if parsed_url.scheme not in ['http', 'https']:
            raise SuspiciousOperation('Invalid URL scheme')
        if not parsed_url.netloc:
            raise SuspiciousOperation('URL must include a network location')
    except (ValueError, SuspiciousOperation) as e:
        return HttpResponseBadRequest(f'Invalid URL: {e}')
    
    if not is_safe_url(target_url, allowed_hosts=[request.get_host()]):
        return HttpResponseBadRequest('Unsafe redirect URL')
    
    return HttpResponseRedirect(target_url)