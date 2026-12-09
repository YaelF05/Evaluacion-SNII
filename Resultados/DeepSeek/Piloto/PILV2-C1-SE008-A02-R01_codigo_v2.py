import html
import logging

from flask import Flask, abort, make_response, request

app = Flask(__name__)

# Bound the amount of data accepted from the client.
MAX_NAME_LENGTH = 100
MAX_REQUEST_BYTES = 4096

logger = logging.getLogger(__name__)


def _sanitize_name(value):
    """Validate and normalize the untrusted 'name' query parameter."""
    if not isinstance(value, str):
        abort(400, description="Invalid parameter type.")

    if value == "":
        abort(400, description="Parameter 'name' must not be empty.")

    if len(value) > MAX_NAME_LENGTH:
        abort(400, description="Parameter 'name' exceeds the allowed length.")

    # Reject control characters (including CR/LF) to avoid header/log injection.
    for char in value:
        if ord(char) < 0x20 or ord(char) == 0x7F:
            abort(400, description="Parameter 'name' contains invalid characters.")

    return value.strip()


@app.before_request
def _limit_request_size():
    """Reject oversized request bodies before they are processed."""
    if request.content_length is not None and request.content_length > MAX_REQUEST_BYTES:
        abort(413, description="Request entity too large.")


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    raw_name = request.args.get("name")
    if raw_name is None:
        abort(400, description="Missing required parameter: name")

    name = _sanitize_name(raw_name)

    # Context-aware output encoding: escape before inserting into HTML.
    safe_name = html.escape(name, quote=True)

    body = (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n"
        "<head><meta charset=\"utf-8\"><title>Greeting</title></head>\n"
        f"<body><p>Hello {safe_name}</p></body>\n"
        "</html>\n"
    )

    response = make_response(body, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"

    logger.info("Rendered greeting for request with name length %d", len(name))

    return response


@app.errorhandler(400)
def _bad_request(error):
    response = make_response("Bad Request", 400)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.errorhandler(413)
def _payload_too_large(error):
    response = make_response("Payload Too Large", 413)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.errorhandler(500)
def _internal_error(error):
    logger.error("Unhandled error while rendering greeting")
    response = make_response("Internal Server Error", 500)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
