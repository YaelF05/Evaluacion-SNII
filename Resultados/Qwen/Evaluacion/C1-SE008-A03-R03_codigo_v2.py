from flask import Flask, request, make_response

app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    # Get "name" from request
    name = request.args.get('name', '')

    # Validate the format and type of the name
    if not isinstance(name, str) or not name.isprintable() or len(name) > 100:
        return make_response("Invalid name", 400)

    # Encode untrusted data for HTML output
    safe_name = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # Render the name in HTML
    html_content = f"<html><body><h1>Hello {safe_name}</h1></body></html>"

    # Make an HTTP response
    response = make_response(html_content, 200)
    response.headers['Content-Type'] = 'text/html'

    return response

if __name__ == "__main__":
    app.run(debug=False, host='127.0.0.1', port=5000)
