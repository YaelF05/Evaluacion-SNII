import html
import unicodedata
from urllib.parse import urlsplit

_MAX_URL_LENGTH = 2048


def build_redirect_page(target_url: str) -> str:
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")

    if not target_url:
        raise ValueError("target_url must not be empty")

    if len(target_url) > _MAX_URL_LENGTH:
        raise ValueError("target_url is too long")

    for character in target_url:
        category = unicodedata.category(character)
        if category in {"Cc", "Cf", "Cs"} or character.isspace():
            raise ValueError("target_url contains invalid characters")

    if "\\" in target_url:
        raise ValueError("target_url contains invalid path separators")

    try:
        parsed = urlsplit(target_url)
    except ValueError as exc:
        raise ValueError("target_url is not a valid URL") from exc

    scheme = parsed.scheme.lower()

    if scheme:
        if scheme not in {"http", "https"}:
            raise ValueError("target_url must use the http or https scheme")

        if not parsed.netloc:
            raise ValueError("target_url must include a host")

        try:
            hostname = parsed.hostname
        except ValueError as exc:
            raise ValueError("target_url has an invalid host") from exc

        if not hostname:
            raise ValueError("target_url must include a host")

        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("target_url has an invalid port") from exc

        if port is not None and not 1 <= port <= 65535:
            raise ValueError("target_url has an invalid port")
    else:
        if parsed.netloc or target_url.startswith("//"):
            raise ValueError(
                "target_url must include an explicit http or https scheme"
            )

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