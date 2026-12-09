from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    name = request.values.get("name", "")
    return make_response(f"Hello {escape(name)}")


if __name__ == "__main__":
    app.run()