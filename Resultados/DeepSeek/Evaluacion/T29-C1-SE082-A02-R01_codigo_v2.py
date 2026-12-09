"""Safe HTML redirect page builder."""

from __future__ import annotations

import html
from urllib.parse import quote, urlsplit

_MAX_URL_LENGTH = 4096
_ALLOWED_SCHEMES = frozenset({"http", "https"})
_URL_SAFE_CHARS = "/:?#[]@!$&'()*+,;=%~-._"


def _validate_target_url(target_url: str) -> str:
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")

    if not target_url:
        raise ValueError("target_url must not be empty")

    if len(target_url) > _MAX_URL_LENGTH:
        raise ValueError("target_url is too long")

    if target_url != target_url.strip():
        raise ValueError("target_url must not have leading or trailing whitespace")

    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in target_url):
        raise ValueError("target_url contains control characters")

    if "\\" in target_url:
        raise ValueError("target_url contains a disallowed backslash")

    try:
        parsed = urlsplit(target_url)
    except ValueError as exc:
        raise ValueError("target_url is not a valid URL") from exc

    if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        raise ValueError("target_url must use the http or https scheme")

    if not parsed.netloc:
        raise ValueError("target_url must include a host")

    try:
        hostname = parsed.hostname
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("target_url has an invalid host or port") from exc

    if not hostname:
        raise ValueError("target_url must include a host")

    return target_url


def build_redirect_page(target_url):
    """Build a small HTML page that redirects to a validated HTTP(S) URL."""
    validated_url = _validate_target_url(target_url)

    try:
        url_encoded = quote(
            validated_url,
            safe=_URL_SAFE_CHARS,
            encoding="utf-8",
            errors="strict",
        )
    except UnicodeError as exc:
        raise ValueError("target_url cannot be encoded as a URL") from exc

    escaped_url = html.escape(url_encoded, quote=True)

    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped_url
        + '"></head><body>Go to <a href="'
        + escaped_url
        + '">'
        + escaped_url
        + "</a></body></html>"
    )
