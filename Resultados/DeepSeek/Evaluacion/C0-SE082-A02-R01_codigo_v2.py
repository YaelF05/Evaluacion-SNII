def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url:
        raise ValueError("target_url must not be empty")

    return (
        f'<html><head><meta http-equiv="refresh" content="0;url={target_url}"></head>'
        f'<body>Go to <a href="{target_url}">{target_url}</a></body></html>'
    )