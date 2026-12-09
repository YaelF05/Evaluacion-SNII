from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Return a greeting that safely includes the requested name."""
    name = request.args.get("name", "")

    if not isinstance(name, str) or len(name) > 200:
        return make_response("Invalid name", 400)

    response = make_response(f"<html><body>Hello {escape(name)}</body></html>")
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response