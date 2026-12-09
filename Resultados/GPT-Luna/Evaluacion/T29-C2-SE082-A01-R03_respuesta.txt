from html import escape
from urllib.parse import urlsplit


def build_redirect_page(target_url):
    """Build a small HTML page with a safe link and meta refresh."""
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > 2048:
        raise ValueError("target_url must be non-empty and at most 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target_url):
        raise ValueError("target_url contains control characters")
    if ";" in target_url:
        raise ValueError("target_url contains an unsupported character")

    try:
        parsed = urlsplit(target_url)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError("target_url must be an absolute HTTP or HTTPS URL")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("target_url must not contain credentials")
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            raise ValueError("target_url has an invalid port")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("target_url is invalid") from exc

    safe_url = escape(target_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + safe_url
        + '"></head><body>Go to <a href="'
        + safe_url
        + '">'
        + safe_url
        + "</a></body></html>"
    )