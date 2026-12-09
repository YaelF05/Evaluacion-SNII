def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise ValueError('target_url must be a string')
    if not target_url.startswith(('http://', 'https://')):
        raise ValueError('target_url must be a valid URL starting with http:// or https://')
    
    return '<html><head><meta http-equiv="refresh" content="0;url={}"></head><body>Go to <a href="{}">{}</a></body></html>'.format(target_url, target_url, target_url)