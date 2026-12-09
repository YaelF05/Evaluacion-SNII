"""Small Flask application exposing a computation endpoint."""

import logging

from flask import Flask, Response
from markupsafe import escape

app = Flask(__name__)

logger = logging.getLogger(__name__)

# Bound the size of the data that is rendered back to the client.
MAX_RESULT_LENGTH = 4096
FALLBACK_RESULT = "No result available"


def do_computation():
    raise Exception("Secret info")


@app.route('/bad', methods=['GET'])
def server_bad():
    '''Invoke do_computation() within a try-except block and return a
    Response with the computation result, failing safely on error.'''
    try:
        result = do_computation()
    except Exception as exc:  # noqa: BLE001 - never let internals escape
        # Log the event type only: the exception message may hold secrets.
        logger.error(
            "computation_failed exception_type=%s",
            type(exc).__name__,
        )
        return Response(
            "An internal error occurred while processing the request.",
            status=500,
            mimetype="text/plain",
        )

    if not isinstance(result, str):
        try:
            result = str(result)
        except Exception:
            logger.error("computation_result_unrenderable")
            result = FALLBACK_RESULT

    result = result[:MAX_RESULT_LENGTH]

    # The payload is untrusted; escape it for the text/plain output context.
    return Response(str(escape(result)), status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=False)