from html import escape
from urllib.parse import quote, urlsplit


def build_redirect_page(target_url):
    """Return a small HTML page linking to and redirecting to an HTTP(S) URL."""
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must contain between 1 and 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target_url):
        raise ValueError("target_url must not contain control characters")
    if any(char.isspace() for char in target_url) or "\\" in target_url:
        raise ValueError("target_url must not contain whitespace or backslashes")

    try:
        parsed = urlsplit(target_url)
        if parsed.scheme.lower() not in ("http", "https"):
            raise ValueError("target_url must use HTTP or HTTPS")
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError("target_url must include a host and no credentials")
        parsed.port  # Validate the port syntax and range.
        parsed.hostname.encode("idna")
    except (UnicodeError, ValueError) as exc:
        raise ValueError("target_url is not a valid HTTP(S) URL") from exc

    safe_url = quote(target_url, safe=":/?&=#%+,-._~")
    escaped_url = escape(safe_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped_url
        + '"></head><body>Go to <a href="'
        + escaped_url
        + '">'
        + escape(safe_url, quote=False)
        + "</a></body></html>"
    )