from flask import Flask, request, make_response
app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    name = request.args.get('name')
    if name is None:
        return 'Name parameter is missing', 400
    response = make_response(f'<html><body><h1>Hello {name}</h1></body></html>')
    return response