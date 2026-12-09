from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096

MAX_NAME_LENGTH = 100


def _error(message, status):
    response = make_response(message, status)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.route("/renderHtml")
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    name = request.args.get("name", "")

    if not isinstance(name, str):
        return _error("Invalid name", 400)
    if len(name) > MAX_NAME_LENGTH:
        return _error("Invalid name", 400)
    if any(not ch.isprintable() for ch in name):
        return _error("Invalid name", 400)

    safe_name = escape(name)
    response = make_response("Hello " + str(safe_name))
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'"
    )
    return response


if __name__ == "__main__":
    app.run(debug=False)