from django.http import HttpResponseRedirect
from django.utils.http import is_safe_url

def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target_url = request.GET.get('url')
    if not target_url:
        return HttpResponseRedirect('/')
    if not is_safe_url(target_url, allowed_hosts=request.get_host()):
        return HttpResponseRedirect('/')
    return HttpResponseRedirect(target_url)