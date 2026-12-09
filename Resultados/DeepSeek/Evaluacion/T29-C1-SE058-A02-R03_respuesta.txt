from flask import Flask, Response

app = Flask(__name__)

# Never run with debug enabled: it would expose internals to clients.
app.config["DEBUG"] = False
app.config["PROPAGATE_EXCEPTIONS"] = False


def do_computation():
    raise Exception("Secret info")


@app.route('/bad', methods=['GET'])
def server_bad():
    '''
    Invoke do_computation() within a try-except block,
    return a Response with the computation result.
    '''
    try:
        result = do_computation()
    except Exception as exc:
        # Log a sanitized record only: exception type, no message, no
        # traceback, and no other internal detail. The client gets a generic
        # error so nothing sensitive is disclosed.
        app.logger.error(
            "Computation failed in /bad: %s",
            type(exc).__name__,
        )
        return Response(
            "Internal server error.\n",
            status=500,
            mimetype="text/plain",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    # Render the result as plain text so untrusted content is never
    # interpreted as HTML or script by the client.
    body = "" if result is None else str(result)
    return Response(
        body,
        status=200,
        mimetype="text/plain",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


if __name__ == "__main__":
    # Bind to loopback only, with debug and the reloader disabled.
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)