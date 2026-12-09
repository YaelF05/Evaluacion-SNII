"""Utilities for building safe HTML redirect pages."""

from __future__ import annotations

import html
from urllib.parse import urlsplit

_MAX_URL_LENGTH = 4096
_ALLOWED_SCHEMES = frozenset({"http", "https"})


def _validate_target_url(target_url: str) -> str:
    """Validate an external redirect target and return it unchanged."""
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url:
        raise ValueError("target_url must not be empty")
    if len(target_url) > _MAX_URL_LENGTH:
        raise ValueError("target_url is too long")

    for char in target_url:
        if char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F:
            raise ValueError("target_url contains invalid characters")

    try:
        parsed = urlsplit(target_url)
        hostname = parsed.hostname
        # Accessing .port validates that any specified port is in range.
        parsed.port
    except ValueError:
        raise ValueError("target_url is not a valid URL") from None

    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise ValueError("target_url must use the http or https scheme")
    if not parsed.netloc or not hostname:
        raise ValueError("target_url must include a host")

    return target_url


def build_redirect_page(target_url):
    """Return a small HTML page that redirects to *target_url*."""
    validated_url = _validate_target_url(target_url)
    escaped_url = html.escape(validated_url, quote=True)

    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + escaped_url
        + '"></head><body>Go to <a href="'
        + escaped_url
        + '">'
        + escaped_url
        + "</a></body></html>"
    )
