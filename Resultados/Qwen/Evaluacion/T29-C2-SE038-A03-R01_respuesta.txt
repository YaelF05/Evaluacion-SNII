from django.http import HttpResponseRedirect
from django.utils.http import is_safe_url

def http_responser_redirect(request):
    target_url = request.GET.get('url')
    if not target_url or not is_safe_url(target_url, allowed_hosts=[request.get_host()]):
        return HttpResponseRedirect('/default-redirect/')
    return HttpResponseRedirect(target_url)