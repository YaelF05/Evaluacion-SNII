import logging
import re

from flask import Flask, make_response, request

app = Flask(__name__)

# Bound the size of external input that we are willing to process or log.
MAX_INPUT_LENGTH = 1024
MAX_QUERY_STRING_LENGTH = 4096
MAX_CONTENT_LENGTH = 16 * 1024
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# Control characters (including CR/LF) allow log forging / injection.
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


def _sanitize_for_log(value: object, max_length: int = MAX_INPUT_LENGTH) -> str:
    """Return a bounded, single-line, control-character-free version of value."""
    if not isinstance(value, str):
        value = "" if value is None else str(value)
    # Truncate before doing any work so the cost is bounded by input size limit.
    truncated = value[:max_length]
    cleaned = _CONTROL_CHARS.sub(" ", truncated)
    cleaned = cleaned.replace("\r", " ").replace("\n", " ")
    return cleaned


@app.errorhandler(413)
def _too_large(_error):
    response = make_response("Request too large", 413)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


@app.route("/log", methods=["GET"])
def log():
    """Log the "input" query parameter as an error.

    The value is treated as untrusted: it is length-bounded, stripped of
    control characters (to prevent log injection), and emitted with a static
    format string so no part of it is interpreted as a format specifier.
    """
    query_string = request.query_string or b""
    if len(query_string) > MAX_QUERY_STRING_LENGTH:
        app.logger.error("Rejected /log request: query string too long")
        response = make_response("Invalid input", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return response

    raw_input = request.args.get("input")
    if raw_input is None:
        app.logger.error("Rejected /log request: missing 'input' parameter")
        response = make_response("Missing required parameter: input", 400)
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return response

    safe_input = _sanitize_for_log(raw_input)
    app.logger.error("User supplied input: %s", safe_input)

    response = make_response("Logged", 200)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Never enable debug mode in a deployed service.
    app.run(host="127.0.0.1", port=8000, debug=False)
