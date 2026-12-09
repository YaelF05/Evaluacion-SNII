"""Flask endpoint that renders a user-supplied name through a Jinja template."""

import logging
import re

from flask import Flask, make_response, render_template_string, request

app = Flask(__name__)

# Hard bounds applied to external input.
MAX_NAME_LENGTH = 100

# Reject control characters (C0/C1, DEL, line/paragraph separators) so that
# the value cannot smuggle terminal control sequences into logs.
_FORBIDDEN_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")

# Static template with autoescaping enabled by Flask for string templates.
GREETING_TEMPLATE = (
    "<!doctype html><html><head><meta charset=\"utf-8\"><title>Greeting</title>"
    "</head><body><h1>Hello {{ name }}</h1></body></html>"
)

ERROR_TEMPLATE = (
    "<!doctype html><html><head><meta charset=\"utf-8\"><title>Error</title>"
    "</head><body><p>{{ message }}</p></body></html>"
)

logger = logging.getLogger(__name__)


def _build_response(body: str, status: int = 200):
    """Wrap a rendered body in a response with hardened headers."""
    response = make_response(body, status)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


def _error_page(status: int):
    """Generic error page that never echoes the rejected input."""
    return _build_response(render_template_string(ERROR_TEMPLATE, message="Invalid name."), status)


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    raw_name = request.args.get("name", "", type=str)

    # Validate type, length and allowed characters of the external value.
    if not isinstance(raw_name, str):
        logger.warning("renderHtml rejected request: name parameter has invalid type")
        return _error_page(400)

    if len(raw_name) > MAX_NAME_LENGTH:
        logger.warning(
            "renderHtml rejected request: name length %d exceeds limit %d",
            len(raw_name),
            MAX_NAME_LENGTH,
        )
        return _error_page(400)

    if _FORBIDDEN_CHARS.search(raw_name):
        logger.warning("renderHtml rejected request: name contains control characters")
        return _error_page(400)

    # Jinja autoescaping encodes the untrusted value for the HTML text context.
    rendered = render_template_string(GREETING_TEMPLATE, name=raw_name)

    logger.info("renderHtml served greeting for name of length %d", len(raw_name))
    return _build_response(rendered, 200)
