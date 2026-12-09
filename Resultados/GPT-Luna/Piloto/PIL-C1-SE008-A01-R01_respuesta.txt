from flask import Flask, make_response, request
from markupsafe import escape

app = Flask(__name__)


@app.get("/renderHtml")
def renderHTML():
    name = request.args.get("name", "", type=str)
    response = make_response(f"<html><body>Hello {escape(name)}</body></html>")
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response