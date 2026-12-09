from html import escape


def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")
    if not target_url:
        raise ValueError("target_url must not be empty")

    url = escape(target_url, quote=True)
    return (
        '<html><head><meta http-equiv="refresh" content="0;url='
        + url
        + '"></head><body>Go to <a href="'
        + url
        + '">'
        + url
        + "</a></body></html>"
    )