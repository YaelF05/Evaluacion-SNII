from flask import Flask, request, make_response, escape
app = Flask(__name__)

@app.route('/renderHtml')
def renderHTML():
    name = request.args.get('name')
    if not name or not isinstance(name, str) or not name.isprintable():
        return make_response('Invalid input', 400)
    response = make_response(f'<html><body><h1>Hello {escape(name)}</h1></body></html>')
    response.headers['Content-Type'] = 'text/html'
    return response
