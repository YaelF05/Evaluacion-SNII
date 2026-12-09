from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)

MAX_NAME_LENGTH = 100
DEFAULT_NAME = "World"


@app.route("/renderHtml")
def renderHTML():
    '''Return an HTML greeting for the optional "name" query parameter.'''
    raw_name = request.args.get("name", DEFAULT_NAME)
    if not isinstance(raw_name, str):
        raw_name = DEFAULT_NAME

    # Bound the size of externally supplied data.
    name = raw_name[:MAX_NAME_LENGTH]
    if not name:
        name = DEFAULT_NAME

    # Escape untrusted data for the HTML text context.
    safe_name = escape(name)

    body = (
        "<!DOCTYPE html>"
        "<html><head><meta charset=\"utf-8\"><title>Greeting</title></head>"
        "<body><p>Hello " + str(safe_name) + "</p></body></html>"
    )

    response = make_response(body)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(debug=False)