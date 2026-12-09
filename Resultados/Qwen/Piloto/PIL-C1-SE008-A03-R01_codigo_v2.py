from flask import Flask, request, make_response

app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    name = request.args.get("name", "")
    
    # Validate the format and type of the input
    if not isinstance(name, str) or not name.isprintable():
        return "Invalid input", 400
    
    # Encode the name to prevent XSS
    safe_name = html.escape(name)
    
    # Render the name in HTML
    response_html = f"<html><body><h1>Hello {safe_name}</h1></body></html>"
    
    # Create an HTTP response
    response = make_response(response_html)
    response.headers['Content-Type'] = 'text/html'
    
    return response

if __name__ == "__main__":
    app.run(debug=False, use_reloader=False)
