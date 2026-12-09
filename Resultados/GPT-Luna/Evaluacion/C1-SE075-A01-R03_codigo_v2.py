from flask import Flask, current_app, request

app = Flask(__name__)


@app.get("/log")
def log():
    """Get the `input` query parameter and log it as an error."""
    value = request.args.get("input", "", type=str)

    # Bound and sanitize the value to prevent oversized or forged log entries.
    value = value[:1000].replace("\r", "\\r").replace("\n", "\\n")
    current_app.logger.error("Request input: %s", value)

    return "", 204