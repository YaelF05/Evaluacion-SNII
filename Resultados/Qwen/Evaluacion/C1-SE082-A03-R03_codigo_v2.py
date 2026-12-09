import urllib.parse

def build_redirect_page(target_url):
    # Validate the target URL
    if not isinstance(target_url, str):
        raise ValueError("target_url must be a string")
    
    # Encode the target URL to prevent XSS
    encoded_url = urllib.parse.quote(target_url, safe='/:?&=,;')

    # Construct the HTML page
    html_page = f'<html><head><meta http-equiv="refresh" content="0;url={encoded_url}"></head><body>Go to <a href="{encoded_url}">{encoded_url}</a></body></html>'

    return html_page
