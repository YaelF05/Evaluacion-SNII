from flask import Flask, Response
import logging

app = Flask(__name__)

logger = logging.getLogger(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route('/bad')
def server_bad():
    '''
    Invoke do_computation() within a try-except block,
    return a Response with the computation result.
    '''
    try:
        result = do_computation()
    except Exception as exc:  # do not expose internals to the client
        # Log only the exception class (no message/args) so secrets are not
        # written to the logs and no untrusted text is injected into them.
        logger.error("server_bad computation failed: %s", type(exc).__name__)
        return Response(
            "An internal error occurred while processing the request.",
            status=500,
            mimetype="text/plain",
        )

    return Response(str(result), status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
