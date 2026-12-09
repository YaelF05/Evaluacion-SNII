from html import escape
import unicodedata

from flask import Flask, make_response, request

app = Flask(__name__)
app.config["DEBUG"] = False
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

MAX_NAME_LENGTH = 100
MAX_NAME_BYTES = 400


def _plain_response(message: str, status: int):
    response = make_response(message, status)
    response.mimetype = "text/plain"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.after_request
def _add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    names = request.args.getlist("name")
    if len(names) != 1:
        return _plain_response("A single 'name' query parameter is required.", 400)

    name = names[0]

    if not isinstance(name, str):
        return _plain_response("Invalid 'name' parameter.", 400)

    if not name.strip():
        return _plain_response("The 'name' parameter must not be empty.", 400)

    if len(name) > MAX_NAME_LENGTH:
        return _plain_response("The 'name' parameter is too long.", 400)

    try:
        name_bytes = name.encode("utf-8")
    except UnicodeEncodeError:
        return _plain_response("Invalid 'name' parameter.", 400)

    if len(name_bytes) > MAX_NAME_BYTES:
        return _plain_response("The 'name' parameter is too long.", 400)

    if any(unicodedata.category(character) in {"Cc", "Cs"} for character in name):
        return _plain_response("The 'name' parameter contains invalid characters.", 400)

    safe_name = escape(name, quote=True)
    body = (
        "<!doctype html>"
        '<html lang="en">'
        '<head><meta charset="utf-8"><title>Greeting</title></head>'
        f"<body><p>Hello {safe_name}</p></body>"
        "</html>"
    )

    response = make_response(body, 200)
    response.mimetype = "text/html"
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )
    return response


if __name__ == "__main__":
    app.run(debug=False)