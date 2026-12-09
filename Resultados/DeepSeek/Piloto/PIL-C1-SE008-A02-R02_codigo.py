from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)

MAX_NAME_LENGTH = 200
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = request.args.get("name", "")

    if not isinstance(name, str) or len(name) > MAX_NAME_LENGTH or "\x00" in name:
        response = make_response("Invalid name", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response

    safe_name = str(escape(name))
    response = make_response(f"Hello {safe_name}")
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response


if __name__ == "__main__":
    app.run(debug=False)