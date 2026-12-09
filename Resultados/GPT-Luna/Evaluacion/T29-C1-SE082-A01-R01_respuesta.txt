def build_redirect_page(target_url):
    """Build a redirect page for an HTTP or HTTPS URL."""
    import html
    from urllib.parse import urlsplit

    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must contain 1 to 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target_url):
        raise ValueError("target_url must not contain control characters")

    try:
        parsed = urlsplit(target_url)
        if (
            parsed.scheme.lower() not in ("http", "https")
            or not parsed.netloc
            or parsed.hostname is None
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError
        parsed.port  # Validate port syntax and range.
    except ValueError as exc:
        raise ValueError("target_url must be a valid absolute HTTP or HTTPS URL") from exc

    escaped_url = html.escape(target_url, quote=True)
    escaped_meta_url = html.escape(target_url, quote=True).replace(";", "&#59;")
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped_meta_url
        + '"></head><body>Go to <a href="'
        + escaped_url
        + '">'
        + escaped_url
        + "</a></body></html>"
    )