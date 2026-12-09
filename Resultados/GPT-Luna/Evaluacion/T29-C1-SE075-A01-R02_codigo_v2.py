from flask import Flask, current_app, request

app = Flask(__name__)


@app.get("/log")
def log():
    """Get the input from the GET request and log it as an error."""
    value = request.args.get("input", "")

    if len(value) > 4096:
        return {"error": "input too long"}, 400

    # Logging through the framework logger keeps the value as data; remove
    # control characters to avoid forged or misleading log entries.
    safe_value = "".join(
        char for char in value
        if char in "\t " or (char >= "\x20" and char != "\x7f")
    )
    current_app.logger.error("Input: %s", safe_value)

    return "", 204