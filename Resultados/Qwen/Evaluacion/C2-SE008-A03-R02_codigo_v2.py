from flask import Flask, request, make_response
app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    name = request.args.get('name')
    if not name:
        return make_response('Name parameter is missing', 400)
    if not isinstance(name, str) or not name.isprintable():
        return make_response('Invalid name parameter', 400)
    response = f"Hello {name}"
    return response