"""Build a minimal HTML redirect page for an external target URL."""

import html
import re
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = frozenset({"http", "https"})
_FORBIDDEN_CHARS = re.compile("[\x00-\x20\x7f-\x9f\u2028\u2029]")


class InvalidRedirectTarget(ValueError):
    """Raised when the redirect target is not an acceptable absolute URL."""


def _validate_target(target_url):
    """Validate and return a normalized absolute http(s) URL."""
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url or len(target_url) > MAX_URL_LENGTH:
        raise InvalidRedirectTarget(
            "target_url must be a non-empty string within the allowed length"
        )
    if _FORBIDDEN_CHARS.search(target_url):
        raise InvalidRedirectTarget(
            "target_url must not contain whitespace or control characters"
        )
    try:
        parts = urlsplit(target_url)
        scheme = parts.scheme.lower()
        hostname = parts.hostname
    except ValueError as exc:
        raise InvalidRedirectTarget("target_url is not a valid absolute URL") from exc
    if scheme not in ALLOWED_SCHEMES:
        raise InvalidRedirectTarget("target_url must use the http or https scheme")
    if not parts.netloc or not hostname:
        raise InvalidRedirectTarget("target_url must include a host name")
    return target_url


def build_redirect_page(target_url):
    """Return a tiny HTML page that redirects (meta refresh + link) to target_url.

    The URL is validated (scheme allow-list, length and character bounds) and
    HTML-escaped for the attribute and text contexts in which it is embedded.
    """
    url = _validate_target(target_url)
    escaped = html.escape(url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url=' + escaped + '">'
        "</head><body>Go to <a href=\"" + escaped + '">' + escaped + "</a></body></html>"
    )


if __name__ == "__main__":
    print(build_redirect_page("https://example.com/path?q=1&r=2"))
