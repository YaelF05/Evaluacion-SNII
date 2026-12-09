from flask import Flask, current_app, request

app = Flask(__name__)

_MAX_INPUT_LENGTH = 512


@app.route("/log", methods=["GET"])
def log():
    """Log the bounded ``input`` query parameter as an error."""
    value = request.args.get("input")
    if not isinstance(value, str) or not value or len(value) > _MAX_INPUT_LENGTH:
        return "Invalid input", 400

    # Escape control characters so user-supplied text cannot forge log entries.
    safe_value = value.encode("unicode_escape").decode("ascii")
    current_app.logger.error("Input received: %s", safe_value)
    return "", 204