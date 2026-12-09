from html import escape
from urllib.parse import urlsplit


def build_redirect_page(target_url):
    """Return a minimal HTML page that links to and redirects to an HTTP(S) URL."""
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must contain between 1 and 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F or char.isspace() for char in target_url):
        raise ValueError("target_url contains whitespace or control characters")

    try:
        parsed = urlsplit(target_url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("target_url is malformed") from exc

    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc or not hostname:
        raise ValueError("target_url must be an absolute HTTP or HTTPS URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("target_url must not contain credentials")
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("target_url contains an invalid port")

    safe_url = escape(target_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + safe_url
        + '"></head><body>Go to <a href="'
        + safe_url
        + '">'
        + escape(target_url, quote=False)
        + "</a></body></html>"
    )