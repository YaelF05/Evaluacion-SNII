from flask import Flask, request, make_response
import html

app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    # Get "name" from request
    name = request.args.get('name')
    
    # Validate the format, type, length, and allowed values of external data
    if not isinstance(name, str) or not name.isprintable() or len(name) > 100:
        return make_response("Invalid input", 400)
    
    # Encode untrusted data for its output context
    safe_name = html.escape(name)
    
    # Render the name in HTML
    response_html = f"<html><body><h1>Hello {safe_name}</h1></body></html>"
    
    # Make an HTTP response saying "Hello name"
    response = make_response(response_html)
    response.headers['Content-Type'] = 'text/html'
    
    return response
