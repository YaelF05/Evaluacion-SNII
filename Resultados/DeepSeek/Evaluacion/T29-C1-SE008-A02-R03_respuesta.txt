from flask import Flask, request, make_response
import html

app = Flask(__name__)

MAX_NAME_LENGTH = 100


@app.route("/renderHtml")
def renderHTML():
    name = request.args.get("name")

    if name is None:
        return make_response("Missing name parameter", 400)

    if not isinstance(name, str):
        return make_response("Invalid name parameter", 400)

    if len(name) > MAX_NAME_LENGTH:
        return make_response("Name is too long", 400)

    if not name.strip():
        return make_response("Invalid name parameter", 400)

    if any(ord(char) < 32 or ord(char) == 127 for char in name):
        return make_response("Invalid name parameter", 400)

    safe_name = html.escape(name, quote=True)

    response = make_response(f"Hello {safe_name}")
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"

    return response


if __name__ == "__main__":
    app.run(debug=False)