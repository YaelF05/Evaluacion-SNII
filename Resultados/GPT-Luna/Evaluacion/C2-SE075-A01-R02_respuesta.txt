from flask import Flask, current_app, request

app = Flask(__name__)

_MAX_INPUT_LENGTH = 1000


@app.route("/log", methods=["GET"])
def log():
    """Log the bounded ``input`` query parameter as an error."""
    value = request.args.get("input", "")
    if len(value) > _MAX_INPUT_LENGTH:
        return "Input too long", 400

    # Remove control characters so user data cannot forge additional log lines.
    safe_value = "".join(character if character.isprintable() else " " for character in value)
    current_app.logger.error("Request input: %s", safe_value)
    return "Logged", 200