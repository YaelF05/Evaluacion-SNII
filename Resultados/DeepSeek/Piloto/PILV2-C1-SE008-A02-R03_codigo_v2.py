from flask import Flask, request, make_response
from markupsafe import escape
import unicodedata

app = Flask(__name__)

MAX_NAME_LENGTH = 200


def _is_valid_name(value):
    if not isinstance(value, str):
        return False
    if len(value) > MAX_NAME_LENGTH:
        return False
    if any(unicodedata.category(ch) in {"Cc", "Cs"} for ch in value):
        return False
    return True


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    name = request.args.get("name", "")

    if not _is_valid_name(name):
        response = make_response("Invalid request")
        response.status_code = 400
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    response = make_response("Hello " + str(escape(name)))
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    return response