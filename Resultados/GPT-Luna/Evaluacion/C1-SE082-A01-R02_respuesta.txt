import html
from urllib.parse import urlsplit


def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must contain 1 to 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target_url):
        raise ValueError("target_url contains control characters")

    try:
        parsed = urlsplit(target_url)
    except ValueError as exc:
        raise ValueError("target_url is malformed") from exc

    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValueError("target_url must be an absolute HTTP or HTTPS URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("target_url must not contain credentials")
    try:
        if not parsed.hostname or parsed.port is not None and not (1 <= parsed.port <= 65535):
            raise ValueError("target_url has an invalid host or port")
    except ValueError as exc:
        raise ValueError("target_url has an invalid host or port") from exc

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