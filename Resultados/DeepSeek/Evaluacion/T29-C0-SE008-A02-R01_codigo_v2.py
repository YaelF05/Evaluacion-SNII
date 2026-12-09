from flask import Flask, request, make_response
from markupsafe import escape

app = Flask(__name__)


@app.route("/renderHtml")
def renderHTML():
    '''
    Get "name" from request,
    render the name in html, make an HTTP response saying "Hello name",
    and return it
    '''
    name = request.args.get("name", "")
    html = f"<html><body><p>Hello {escape(name)}</p></body></html>"
    response = make_response(html)
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


if __name__ == "__main__":
    app.run()