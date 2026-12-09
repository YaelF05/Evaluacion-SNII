from flask import Flask, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096

MAX_QUERY_LENGTH = 4096
MAX_INPUT_LENGTH = 1000


@app.route("/log", methods=["GET"])
def log():
    """Get the ``input`` query parameter and log it as an error."""
    if len(request.query_string) > MAX_QUERY_LENGTH:
        return "Request too large", 413

    values = request.args.getlist("input")
    if len(values) != 1:
        return "Provide exactly one input parameter", 400

    value = values[0]
    if len(value) > MAX_INPUT_LENGTH:
        return "Input too large", 400

    # Remove control characters to prevent forged or misleading log entries.
    safe_value = "".join(
        char if char.isprintable() else " "
        for char in value
    )
    app.logger.error("User input: %s", safe_value)
    return "Logged", 200