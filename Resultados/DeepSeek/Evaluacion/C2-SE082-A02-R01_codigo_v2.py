"""HTML redirect page builder with strict target URL validation."""

import html
from urllib.parse import urlsplit, urlunsplit

ALLOWED_SCHEMES = frozenset({"http", "https"})
MAX_URL_LENGTH = 2048


def _validate_target_url(target_url: str) -> str:
    """Validate and normalize the redirect target.

    Raises TypeError/ValueError when the target is not an absolute http(s) URL.
    """
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a str")
    if not target_url:
        raise ValueError("target_url must not be empty")
    if len(target_url) > MAX_URL_LENGTH:
        raise ValueError("target_url is too long")
    for char in target_url:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            raise ValueError("target_url contains control characters")

    try:
        parts = urlsplit(target_url)
        hostname = parts.hostname
        port = parts.port  # validates the port and raises ValueError when invalid
    except ValueError as exc:
        raise ValueError("target_url is not a valid URL") from exc

    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise ValueError("target_url scheme is not allowed")
    if not hostname:
        raise ValueError("target_url must include a host")
    if port is not None and not (0 < port <= 65535):
        raise ValueError("target_url port is out of range")

    return urlunsplit(
        (scheme, parts.netloc, parts.path, parts.query, parts.fragment)
    )


def build_redirect_page(target_url: str) -> str:
    """Return a minimal HTML page that redirects the browser to ``target_url``."""
    safe_url = _validate_target_url(target_url)
    encoded = html.escape(safe_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url={url}">'
        '</head><body>Go to <a href="{url}">{url}</a></body></html>'
    ).format(url=encoded)
