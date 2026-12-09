from flask import Flask, request, make_response
app = Flask(__name__)

@app.route('/renderHtml')
def renderHTML():
    name = request.args.get('name', '')
    if not name:
        return make_response('Name parameter is required', 400)
    response = f'Hello {name}'
    return make_response(response, 200)