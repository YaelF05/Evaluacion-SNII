from flask import Flask, current_app, request

app = Flask(__name__)

MAX_INPUT_LENGTH = 1024


@app.route("/log", methods=["GET"])
def log():
    """Log a bounded input value from the GET request as an error."""
    values = request.args.getlist("input")
    if len(values) != 1:
        return {"error": "A single input parameter is required."}, 400

    value = values[0]
    if not value or len(value) > MAX_INPUT_LENGTH:
        return {"error": "Input must contain between 1 and 1024 characters."}, 400

    safe_value = "".join(
        character if character.isprintable() else " "
        for character in value
    )
    current_app.logger.error("Request input: %s", safe_value)
    return {"status": "logged"}, 200