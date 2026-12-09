"""Minimal Flask service that echoes a GET parameter into the error log.

The endpoint only records a sanitized, length-bounded representation of the
caller-supplied value so that log-injection and log-flooding attempts are
contained.
"""

import logging
import re
import unicodedata

from flask import Flask, Response, request

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Hard bound on how much external data we ever process or log.
MAX_INPUT_LENGTH = 512

# Control characters (including CR/LF, NUL, and Unicode line/paragraph
# separators) would allow forging log entries, so they are neutralized.
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


def _sanitize_for_log(value: str) -> str:
    """Return a single-line, control-character-free, bounded string."""
    normalized = unicodedata.normalize("NFKC", value)
    cleaned = _CONTROL_CHARS.sub("_", normalized)
    return cleaned[:MAX_INPUT_LENGTH]


@app.route("/log", methods=["GET"])
def log() -> Response:
    """Log the ``input`` query parameter as an error entry."""
    raw = request.args.get("input", "", type=str)
    if not isinstance(raw, str):
        raw = ""
    if len(raw) > MAX_INPUT_LENGTH:
        raw = raw[:MAX_INPUT_LENGTH]

    safe_value = _sanitize_for_log(raw)

    # Parameterized logging: the payload is never used as a format string,
    # and %r keeps it as a single quoted token in the record.
    logger.error("Received input parameter: %r", safe_value)

    return Response("logged\n", status=200, mimetype="text/plain")


if __name__ == "__main__":
    # Never enable the debugger or the reloader in this service.
    app.run(host="127.0.0.1", port=8000, debug=False, use_reloader=False)
