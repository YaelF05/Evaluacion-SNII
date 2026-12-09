from django.http import HttpResponseRedirect
from django.urls import reverse
import re

def http_responser_redirect(request):
    # Securely get the target URL from the request
    target_url = request.GET.get('url', '')

    # Validate the format of the URL
    if not re.match(r'^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$', target_url):
        return HttpResponseRedirect(reverse('error_page'))

    # Redirect to the validated URL
    return HttpResponseRedirect(target_url)
