from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    """Return an HTML response greeting the supplied name."""
    values = request.args.getlist("name")
    if len(values) != 1:
        return make_response("A single name parameter is required.\n", 400)

    name = values[0]
    if len(name) > 200 or any(ord(char) < 32 or ord(char) == 127 for char in name):
        return make_response("Invalid name parameter.\n", 400)

    response = make_response(f"Hello {escape(name)}", 200)
    response.mimetype = "text/html"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'none'; script-src 'none'; "
        "base-uri 'none'; frame-ancestors 'none'"
    )
    return response


if __name__ == "__main__":
    app.run(debug=False)