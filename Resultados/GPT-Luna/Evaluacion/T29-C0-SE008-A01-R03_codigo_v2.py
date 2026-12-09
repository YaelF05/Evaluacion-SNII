from flask import Flask, request, make_response

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    name = request.args.get("name", "")
    response = make_response(f"<html><body>Hello {name}</body></html>")
    response.headers["Content-Type"] = "text/html"
    return response