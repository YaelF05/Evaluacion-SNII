from html import escape

from flask import Flask, make_response, request

app = Flask(__name__)

MAX_QUERY_BYTES = 8192
MAX_NAME_LENGTH = 500


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Return a greeting containing the escaped ``name`` query parameter."""
    if len(request.query_string) > MAX_QUERY_BYTES:
        return make_response("Bad Request", 400)

    name = request.args.get("name", "")
    if len(name) > MAX_NAME_LENGTH:
        return make_response("Bad Request", 400)

    response = make_response(f"Hello {escape(name, quote=True)}", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response