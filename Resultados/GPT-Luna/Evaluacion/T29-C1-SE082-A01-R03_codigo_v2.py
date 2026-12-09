def build_redirect_page(target_url):
    import html
    from urllib.parse import urlsplit

    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must be between 1 and 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target_url):
        raise ValueError("target_url must not contain control characters")

    try:
        parsed = urlsplit(target_url)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError("target_url must be an absolute HTTP or HTTPS URL")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("target_url must not contain credentials")
        parsed.port  # Validate that any port is well-formed.
    except ValueError as exc:
        raise ValueError("target_url must be a valid absolute HTTP or HTTPS URL") from exc

    escaped_url = html.escape(target_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped_url
        + '"></head><body>Go to <a href="'
        + escaped_url
        + '">'
        + escaped_url
        + "</a></body></html>"
    )