import urllib.parse

def build_redirect_page(target_url):
    # Validate the target_url
    if not isinstance(target_url, str):
        raise ValueError("target_url must be a string")
    
    # Encode the target_url to prevent injection
    encoded_url = urllib.parse.quote(target_url, safe='/:?&=;+')

    # Construct the HTML page
    html_content = f'<html><head><meta http-equiv="refresh" content="0;url={encoded_url}"></head><body>Go to <a href="{encoded_url}">{encoded_url}</a></body></html>'

    return html_content
