import html
import re

from flask import Flask, make_response, request

app = Flask(__name__)
app.config.update(
    DEBUG=False,
    TESTING=False,
    MAX_CONTENT_LENGTH=16 * 1024,
)

_MAX_QUERY_STRING_LENGTH = 4096
_MAX_NAME_LENGTH = 100
_MAX_NAME_BYTES = 400
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f\u2028\u2029]")


def _bad_request():
    response = make_response("Bad Request", 400)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.after_request
def _set_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    )
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    if len(request.query_string) > _MAX_QUERY_STRING_LENGTH:
        return _bad_request()

    names = request.args.getlist("name")
    if len(names) > 1:
        return _bad_request()

    name = names[0] if names else ""

    if not isinstance(name, str):
        return _bad_request()

    if len(name) > _MAX_NAME_LENGTH:
        return _bad_request()

    if _CONTROL_CHARS.search(name):
        return _bad_request()

    try:
        if len(name.encode("utf-8")) > _MAX_NAME_BYTES:
            return _bad_request()
    except UnicodeEncodeError:
        return _bad_request()

    safe_name = html.escape(name, quote=True)
    response = make_response(f"<h1>Hello {safe_name}</h1>", 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)