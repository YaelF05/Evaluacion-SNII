from html import escape


def build_redirect_page(target_url):
    if not isinstance(target_url, str):
        raise TypeError("target_url must be a string")

    url = escape(target_url, quote=True)
    return (
        f'<html><head><meta http-equiv="refresh" content="0;url={url}"></head>'
        f'<body>Go to <a href="{url}">{url}</a></body></html>'
    )