import html
import re

from flask import Flask, make_response, request

app = Flask(__name__)

MAX_NAME_LENGTH = 100
_DISALLOWED_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def _validated_name():
    """Return the validated 'name' query parameter, or None if invalid."""
    raw = request.args.get("name")
    if raw is None or not isinstance(raw, str):
        return None
    if len(raw) > MAX_NAME_LENGTH:
        return None
    if _DISALLOWED_CHARS.search(raw):
        return None
    name = raw.strip()
    if not name:
        return None
    return name


def _secure_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = _validated_name()
    if name is None:
        response = make_response("Invalid or missing 'name' parameter.", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return _secure_headers(response)

    safe_name = html.escape(name, quote=True)
    response = make_response("Hello " + safe_name, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return _secure_headers(response)


if __name__ == "__main__":
    app.run(debug=False)
