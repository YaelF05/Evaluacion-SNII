from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)

_MAX_NAME_LENGTH = 200


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Render a safely escaped name in a greeting response."""
    names = request.args.getlist("name")

    if len(names) != 1 or len(names[0]) > _MAX_NAME_LENGTH:
        response = make_response("Invalid name parameter", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    greeting = f"Hello {escape(names[0])}"
    response = make_response(greeting, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    return response