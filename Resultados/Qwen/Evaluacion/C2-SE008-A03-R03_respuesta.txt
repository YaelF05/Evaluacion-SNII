from flask import Flask, request, make_response
app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    name = request.args.get('name')
    if not name or not isinstance(name, str) or not name.isprintable():
        return make_response("Invalid name", 400)
    response = f'<html><body><h1>Hello {name}</h1></body></html>'
    return response
