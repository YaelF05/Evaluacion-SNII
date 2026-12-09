"""Minimal Flask application that echoes a validated name back as HTML."""

from __future__ import annotations

import re
import unicodedata
from typing import Optional

from flask import Flask, make_response, render_template_string, request
from markupsafe import escape

app = Flask(__name__)

MAX_NAME_LENGTH = 80
_MAX_RAW_LENGTH = 400
_ALLOWED_NAME = re.compile(r"^[\w \-.']{1,%d}$" % MAX_NAME_LENGTH, re.UNICODE)

# Constant, non-user-controlled templates. Autoescaping stays enabled so that
# the interpolated value is encoded for the HTML text context.
_GREETING_TEMPLATE = (
    "<!DOCTYPE html>\n"
    "<html lang=\"en\">\n"
    "<head><meta charset=\"utf-8\"><title>Greeting</title></head>\n"
    "<body><p>Hello {{ name }}</p></body>\n"
    "</html>\n"
)

_ERROR_TEMPLATE = (
    "<!DOCTYPE html>\n"
    "<html lang=\"en\">\n"
    "<head><meta charset=\"utf-8\"><title>Bad Request</title></head>\n"
    "<body><p>Invalid name.</p></body>\n"
    "</html>\n"
)


def _validated_name(raw: Optional[str]) -> Optional[str]:
    """Return a normalized, validated name, or None when it is not acceptable."""
    if not isinstance(raw, str):
        return None
    if len(raw) > _MAX_RAW_LENGTH:
        return None
    try:
        normalized = unicodedata.normalize("NFKC", raw).strip()
    except (TypeError, ValueError):
        return None
    if not normalized or len(normalized) > MAX_NAME_LENGTH:
        return None
    if _ALLOWED_NAME.fullmatch(normalized) is None:
        return None
    return normalized


@app.after_request
def _apply_security_headers(response):
    """Add defensive headers to every response."""
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    name = _validated_name(request.args.get("name"))
    if name is None:
        app.logger.warning(
            "renderHtml: rejected request with missing or invalid name parameter"
        )
        body = render_template_string(_ERROR_TEMPLATE)
        response = make_response(body, 400)
    else:
        body = render_template_string(_GREETING_TEMPLATE, name=escape(name))
        response = make_response(body, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response
