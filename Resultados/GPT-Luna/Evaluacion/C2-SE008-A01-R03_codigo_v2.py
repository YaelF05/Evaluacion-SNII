from flask import Flask, make_response, request
from html import escape

app = Flask(__name__)
app.config["DEBUG"] = False
app.config["TESTING"] = False

_MAX_NAME_LENGTH = 200


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Render a validated name in an HTML response."""
    names = request.args.getlist("name")
    if len(names) != 1:
        response = make_response("Invalid name", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return response

    name = names[0]
    if len(name) > _MAX_NAME_LENGTH or any(
        ord(char) < 32 and char != "\t" for char in name
    ):
        response = make_response("Invalid name", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return response

    safe_name = escape(name, quote=True)
    response = make_response("Hello " + safe_name, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'"
    )
    return response