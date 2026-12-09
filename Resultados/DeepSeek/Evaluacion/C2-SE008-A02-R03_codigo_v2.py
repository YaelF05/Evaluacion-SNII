from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)

MAX_NAME_LENGTH = 100


@app.route("/renderHtml", methods=["GET"])
def renderHTML():
    '''Return an HTML page greeting the "name" query parameter.'''
    name = request.args.get("name")
    if name is None:
        name = ""
    if not isinstance(name, str):
        name = ""
    name = name.strip()
    if len(name) > MAX_NAME_LENGTH:
        name = name[:MAX_NAME_LENGTH]

    safe_name = escape(name)
    body = (
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Greeting</title></head><body><p>Hello "
        f"{safe_name}</p></body></html>"
    )

    response = make_response(body, 200)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response
