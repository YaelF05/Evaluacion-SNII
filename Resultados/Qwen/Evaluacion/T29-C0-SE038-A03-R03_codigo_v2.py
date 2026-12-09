from django.http import HttpResponseRedirect

def http_responser_redirect(request):
    target_url = request.GET.get('url')
    if target_url:
        return HttpResponseRedirect(target_url)
    else:
        return HttpResponseRedirect('/')
