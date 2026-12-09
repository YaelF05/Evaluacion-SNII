from django.http import HttpResponseRedirect

def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    target_url = request.GET.get('url') or request.GET.get('next')

    if not target_url:
        target_url = request.POST.get('url') or request.POST.get('next')

    if not target_url:
        target_url = '/'

    return HttpResponseRedirect(target_url)