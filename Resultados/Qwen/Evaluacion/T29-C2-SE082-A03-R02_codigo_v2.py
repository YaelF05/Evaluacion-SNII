def build_redirect_page(target_url):
    # Validate the format of the target_url
    if not isinstance(target_url, str):
        raise ValueError('target_url must be a string')
    if not target_url.startswith(('http://', 'https://')):
        raise ValueError('target_url must start with http:// or https://')

    # Encode the target_url for HTML output
    encoded_url = target_url.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    # Construct the HTML page with meta refresh and a clickable link
    html_page = f'<html><head><meta http-equiv="refresh" content="0;url={encoded_url}"></head><body>Go to <a href="{encoded_url}">{encoded_url}</a></body></html>'
    return html_page