from flask import request, current_app, Flask

app = Flask(__name__)


@app.route("/log")
def log():
    """Get the "input" from the GET request and log it as an error."""
    input_value = request.args.get("input")
    current_app.logger.error(input_value)
    return ""
