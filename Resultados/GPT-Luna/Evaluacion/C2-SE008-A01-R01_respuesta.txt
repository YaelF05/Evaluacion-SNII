from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)


@app.get("/renderHtml")
def render_html():
    """Return a greeting containing the supplied name as escaped HTML."""
    name_values = request.args.getlist("name")
    if len(name_values) > 1:
        return make_response("Invalid request", 400)

    name = name_values[0] if name_values else ""
    if len(name) > 200:
        return make_response("Invalid request", 400)

    response = make_response(f"Hello {escape(name)}", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response