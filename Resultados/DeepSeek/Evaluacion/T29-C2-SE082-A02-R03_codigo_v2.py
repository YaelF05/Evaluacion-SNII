"""Build a minimal HTML redirect page for a validated target URL."""

import html
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = frozenset({"http", "https"})


def _validate_target_url(target_url):
    """Validate that target_url is a bounded absolute http(s) URL.

    Raises TypeError/ValueError when the value cannot be used safely.
    """
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a str")

    if not target_url:
        raise ValueError("target_url must not be empty")

    if len(target_url) > MAX_URL_LENGTH:
        raise ValueError("target_url exceeds the maximum allowed length")

    for char in target_url:
        codepoint = ord(char)
        # Reject C0/C1 control characters (NUL, CR, LF, TAB, ...) and DEL.
        if codepoint < 0x20 or codepoint == 0x7F or 0x80 <= codepoint <= 0x9F:
            raise ValueError("target_url contains control characters")

    try:
        parts = urlsplit(target_url)
        hostname = parts.hostname
    except ValueError as exc:
        raise ValueError("target_url is not a valid URL") from exc

    if parts.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError("target_url must use the http or https scheme")

    if not parts.netloc or not hostname:
        raise ValueError("target_url must be absolute and include a host")

    return target_url


def build_redirect_page(target_url):
    """Return a small HTML page that redirects to and links to target_url."""
    url = _validate_target_url(target_url)
    escaped = html.escape(url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped
        + '"></head><body>Go to <a href="'
        + escaped
        + '">'
        + escaped
        + "</a></body></html>"
    )
