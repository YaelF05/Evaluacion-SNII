from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    name = request.args.get("name", "")
    html = f"<h1>Hello {escape(name)}</h1>"
    response = make_response(html)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


if __name__ == "__main__":
    app.run(debug=True)