from flask import Flask, request, make_response
from html import escape

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    name = escape(request.args.get("name", ""), quote=True)
    response = make_response(f"<html><body>Hello {name}</body></html>")
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response