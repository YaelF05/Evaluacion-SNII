from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = request.args.get("name", "", type=str)

    # Bound input size and escape it for safe HTML rendering.
    if len(name) > 200:
        return make_response("Invalid name", 400)

    safe_name = escape(name)
    response = make_response(f"<html><body>Hello {safe_name}</body></html>", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response