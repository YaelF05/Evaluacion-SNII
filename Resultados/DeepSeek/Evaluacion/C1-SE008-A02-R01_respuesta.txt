from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)

_MAX_QUERY_STRING_LENGTH = 2048
_MAX_NAME_LENGTH = 100


def _is_valid_name(value: object) -> bool:
    if not isinstance(value, str):
        return False
    if not value or len(value) > _MAX_NAME_LENGTH:
        return False
    return all(char.isprintable() for char in value)


def _html_response(body: str, status: int = 200):
    response = make_response(body, status)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    if len(request.query_string) > _MAX_QUERY_STRING_LENGTH:
        return _html_response("Invalid name", 400)

    names = request.args.getlist("name")
    if len(names) != 1:
        return _html_response("Invalid name", 400)

    name = names[0]
    if not _is_valid_name(name):
        return _html_response("Invalid name", 400)

    return _html_response(f"Hello {escape(name)}", 200)


if __name__ == "__main__":
    app.run(debug=False)