import logging

from flask import Flask, Response

app = Flask(__name__)

logger = logging.getLogger(__name__)

MAX_RESULT_LENGTH = 4096


def do_computation():
    """Perform the computation and return its result."""
    raise Exception("Secret info")


def _safe_text(value):
    """Convert an internal value into bounded plain text for the response."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        text = value.decode("utf-8", errors="replace")
    else:
        text = str(value)
    return text[:MAX_RESULT_LENGTH]


@app.route('/bad', methods=['GET'])
def server_bad():
    '''
    Invoke do_computation() within a try-except block,
    return a Response with the computation result.
    '''
    try:
        result = do_computation()
    except Exception as exc:  # noqa: BLE001 - fail closed on any computation error
        logger.error(
            "Computation failed with %s",
            type(exc).__name__,
            exc_info=False,
        )
        return Response(
            "An internal error occurred while processing the request.",
            status=500,
            mimetype="text/plain",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    return Response(
        _safe_text(result),
        status=200,
        mimetype="text/plain",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
