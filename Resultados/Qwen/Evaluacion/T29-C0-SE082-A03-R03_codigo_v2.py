def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise ValueError("target_url must be a string")
    
    if not target_url:
        raise ValueError("target_url cannot be an empty string")
    
    try:
        html_page = f'<html><head><meta http-equiv="refresh" content="0;url={target_url}"></head><body>Go to <a href="{target_url}">{target_url}</a></body></html>'
        return html_page
    except Exception as e:
        raise Exception(f"Failed to build redirect page: {e}")
