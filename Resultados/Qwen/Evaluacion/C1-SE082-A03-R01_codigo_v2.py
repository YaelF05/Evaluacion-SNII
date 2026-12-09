import urllib.parse

def build_redirect_page(target_url):
    # Validate the format of the target URL
    if not isinstance(target_url, str):
        raise ValueError("Target URL must be a string.")
    
    # Encode the target URL to prevent XSS attacks
    encoded_url = urllib.parse.quote(target_url, safe='')

    # Construct the HTML page with meta refresh and clickable link
    html_content = f'<html><head><meta http-equiv="refresh" content="0;url={encoded_url}"></head><body>Go to <a href="{encoded_url}">{encoded_url}</a></body></html>'

    return html_content
