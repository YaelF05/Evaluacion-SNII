from flask import Flask, request, make_response
import html

app = Flask(__name__)

@app.route("/renderHtml")
def renderHTML():
    # Get "name" from request
    name = request.args.get('name', '')

    # Validate the format and type of the input
    if not isinstance(name, str) or len(name) > 100:
        return make_response("Invalid input", 400)

    # Encode the name to prevent XSS
    safe_name = html.escape(name)

    # Render the name in HTML
    response = f"<html><body><h1>Hello {safe_name}</h1></body></html>"

    # Return the HTTP response
    return make_response(response, 200)

if __name__ == "__main__":
    app.run(debug=False)
