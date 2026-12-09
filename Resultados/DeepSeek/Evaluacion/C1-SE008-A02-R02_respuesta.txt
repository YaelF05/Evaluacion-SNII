from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False)

MAX_QUERY_LENGTH = 2048
MAX_NAME_LENGTH = 100


def _validated_name():
    if len(request.query_string) > MAX_QUERY_LENGTH:
        return None

    values = request.args.getlist("name")
    if len(values) != 1:
        return None

    name = values[0]
    if not isinstance(name, str):
        return None
    if len(name) > MAX_NAME_LENGTH:
        return None
    if not name or not name.isprintable():
        return None

    name = name.strip()
    if not name:
        return None

    return name


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = _validated_name()
    if name is None:
        response = make_response("Invalid request", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    safe_name = escape(name)
    response = make_response(f"Hello {safe_name}", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(debug=False)