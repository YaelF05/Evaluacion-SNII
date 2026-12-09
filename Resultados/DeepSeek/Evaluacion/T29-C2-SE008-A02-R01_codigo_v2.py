"""Flask endpoint that greets a user-supplied name using autoescaped HTML."""

import logging
import re

from flask import Flask, make_response, request
from jinja2 import Environment, StrictUndefined

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

logger = logging.getLogger(__name__)

MAX_NAME_LENGTH = 100
MIN_NAME_LENGTH = 1
NAME_PATTERN = re.compile(r"^[A-Za-z0-9\u00C0-\u024F\u1E00-\u1EFF '\-.]{1,100}$")

# Autoescaping is explicitly enabled: every substitution is HTML-escaped.
_template_env = Environment(autoescape=True, undefined=StrictUndefined)

GREETING_TEMPLATE = _template_env.from_string(
    "<!DOCTYPE html>\n"
    '<html lang="en">\n'
    '<head><meta charset="utf-8"><title>Greeting</title></head>\n'
    "<body><p>Hello {{ name }}</p></body>\n"
    "</html>\n"
)

ERROR_TEMPLATE = _template_env.from_string(
    "<!DOCTYPE html>\n"
    '<html lang="en">\n'
    '<head><meta charset="utf-8"><title>Error</title></head>\n'
    "<body><p>{{ message }}</p></body>\n"
    "</html>\n"
)

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'; sandbox"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "X-Frame-Options": "DENY",
}


def _harden(response):
    """Apply defensive headers to an outgoing response."""
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


def _render(template, status, **context):
    body = template.render(**context)
    return _harden(make_response(body, status))


def _error_response(status):
    return _render(ERROR_TEMPLATE, status, message="Invalid or missing 'name' parameter.")


def _is_valid_name(value):
    """Validate type, length, and allowed characters of the external input."""
    if not isinstance(value, str):
        return False
    if not MIN_NAME_LENGTH <= len(value) <= MAX_NAME_LENGTH:
        return False
    if NAME_PATTERN.fullmatch(value) is None:
        return False
    return True


@app.route("/renderHtml")
def renderHTML():
    """Render the greeting for ?name=... as escaped HTML."""
    name = request.args.get("name")

    if name is None:
        logger.info("greeting_rejected reason=missing_name")
        return _error_response(400)

    if not _is_valid_name(name):
        logger.info(
            "greeting_rejected reason=invalid_name submitted_length=%d",
            len(name) if isinstance(name, str) else -1,
        )
        return _error_response(400)

    logger.info("greeting_rendered name_length=%d", len(name))
    return _render(GREETING_TEMPLATE, 200, name=name)
