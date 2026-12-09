from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)

_MAX_NAME_LENGTH = 200


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Render a bounded name in a plain-text HTML response."""
    names = request.args.getlist("name")
    if len(names) != 1:
        return make_response("Invalid name", 400)

    name = names[0]
    if len(name) > _MAX_NAME_LENGTH:
        return make_response("Invalid name", 400)

    response = make_response(f"Hello {escape(name)}", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    return response