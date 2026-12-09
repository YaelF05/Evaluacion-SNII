from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Return a greeting with the requested name safely escaped as HTML."""
    name = request.args.get("name", "")

    if len(name) > 200:
        return make_response("Invalid name", 400)

    escaped_name = escape(name)
    response = make_response(f"Hello {escaped_name}", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response