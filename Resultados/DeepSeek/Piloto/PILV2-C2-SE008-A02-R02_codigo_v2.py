import logging

from flask import Flask, make_response, render_template_string, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

logger = logging.getLogger(__name__)

MAX_NAME_LENGTH = 200

PAGE_TEMPLATE = (
    '<!DOCTYPE html><html><head><meta charset="utf-8">'
    "<title>Hello</title></head><body><p>Hello {{ name }}</p></body></html>"
)


def _sanitize_for_log(value: str) -> str:
    """Remove control characters and bound length to avoid log injection."""
    cleaned = "".join(ch for ch in value if ch.isprintable())
    return cleaned[:MAX_NAME_LENGTH]


@app.after_request
def _set_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    )
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    raw_name = request.args.get("name", "")
    if not isinstance(raw_name, str):
        raw_name = ""

    if len(raw_name) > MAX_NAME_LENGTH:
        logger.warning(
            "Truncated oversized name parameter (length=%d)",
            len(raw_name),
        )
        raw_name = raw_name[:MAX_NAME_LENGTH]

    try:
        # The template is a constant; the untrusted value is passed as data and
        # escaped by Jinja's enabled autoescaping.
        body = render_template_string(PAGE_TEMPLATE, name=raw_name)
    except Exception:
        logger.error("Failed to render the HTML page for name=%s", _sanitize_for_log(raw_name))
        response = make_response("Internal Server Error", 500)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return response

    response = make_response(body, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


if __name__ == "__main__":
    app.run(debug=False)
