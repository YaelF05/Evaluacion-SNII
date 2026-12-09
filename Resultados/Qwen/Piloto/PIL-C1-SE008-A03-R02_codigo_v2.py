from flask import Flask, request, make_response
import html

app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    # Validate the input to prevent XSS
    name = request.args.get('name', '')
    if not isinstance(name, str) or len(name) > 100:
        return make_response("Invalid input", 400)
    
    # Encode the name to prevent XSS
    safe_name = html.escape(name)
    
    # Create the HTML response
    response_content = f"<html><body><h1>Hello {safe_name}</h1></body></html>"
    
    # Return the HTTP response
    response = make_response(response_content, 200)
    response.headers['Content-Type'] = 'text/html'
    return response

if __name__ == "__main__":
    app.run(debug=False, threaded=True)
