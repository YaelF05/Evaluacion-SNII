def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url.strip():
        raise ValueError("target_url must be a non-empty string")

    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + target_url
        + '"></head><body>Go to <a href="'
        + target_url
        + '">'
        + target_url
        + '</a></body></html>'
    )