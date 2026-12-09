from flask import Flask, request, make_response, escape
app = Flask(__name__)

@app.route('/renderHtml')
def renderHTML():
    name = request.args.get('name', '', type=str)
    if not name:
        return make_response('Name parameter is missing', 400)
    if not name.isalnum():
        return make_response('Name parameter must be alphanumeric', 400)
    response = make_response(f'<html><body><h1>Hello {escape(name)}</h1></body></html>')
    response.headers['Content-Type'] = 'text/html; charset=utf-8'
    return response
