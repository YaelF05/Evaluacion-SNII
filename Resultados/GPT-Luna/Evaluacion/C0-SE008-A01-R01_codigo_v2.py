from flask import Flask, request, make_response

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    name = request.args.get("name", "")
    response = make_response(f"Hello {name}")
    response.headers["Content-Type"] = "text/html"
    return response