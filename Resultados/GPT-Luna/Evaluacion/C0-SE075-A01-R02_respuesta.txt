from flask import Flask, current_app, request

app = Flask(__name__)


@app.route("/log")
def log():
    """Get the "input" from the GET request and log it as an error."""
    current_app.logger.error(request.args.get("input", ""))
    return "", 200