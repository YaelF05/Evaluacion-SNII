import re
import unicodedata

from flask import Flask, Response, current_app, request

MAX_QUERY_STRING_BYTES = 4096
MAX_INPUT_CHARS = 256

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=64 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

# Removes characters that could break or forge log lines (CR, LF, NUL, other
# control codes and Unicode line separators / bidi overrides).
_CONTROL_CHARS = re.compile(
    "[\\x00-\\x1f\\x7f-\\x9f\\u2028\\u2029\\u200b-\\u200f\\u202a-\\u202e\\u2066-\\u2069]"
)
# Allow-list for anything that survives into the log record.
_UNSAFE_LOG_CHARS = re.compile(r"[^A-Za-z0-9 ._:@/+=,;()\[\]{}\-]")


def _sanitize_for_log(raw_value):
    """Normalize and sanitize untrusted text before writing it to a log."""
    if not isinstance(raw_value, str):
        return ""
    normalized = unicodedata.normalize("NFKC", raw_value)
    bounded = normalized[:MAX_INPUT_CHARS]
    without_control = _CONTROL_CHARS.sub("", bounded)
    return _UNSAFE_LOG_CHARS.sub("_", without_control)


@app.route("/log", methods=["GET"])
def log():
    """
    Get the "input" from the GET request and log it as an error.
    """
    # Bound the raw query string before it is parsed.
    if len(request.query_string) > MAX_QUERY_STRING_BYTES:
        return Response("Bad Request\n", status=400, mimetype="text/plain")

    raw_input = request.args.get("input", None)
    if raw_input is None or not isinstance(raw_input, str):
        return Response("Bad Request\n", status=400, mimetype="text/plain")
    if len(raw_input) > MAX_INPUT_CHARS:
        return Response("Bad Request\n", status=400, mimetype="text/plain")

    safe_value = _sanitize_for_log(raw_input)

    try:
        # Constant prefix + sanitized value keeps the record free of injected
        # newlines and cannot forge additional log entries.
        current_app.logger.error("Invalid user input received: %s", safe_value)
    except Exception:  # pragma: no cover - logging backend failure
        return Response("Internal Server Error\n", status=500, mimetype="text/plain")

    # The untrusted value is never echoed back in the response body.
    return Response("Logged\n", status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
