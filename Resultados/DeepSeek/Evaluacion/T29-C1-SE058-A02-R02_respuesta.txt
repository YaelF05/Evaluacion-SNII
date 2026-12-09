from flask import Flask, Response

app = Flask(__name__)
app.config.update(DEBUG=False, TESTING=False)


def do_computation():
    raise Exception("Secret info")


@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
        return Response(str(result), status=200, mimetype="text/plain")
    except Exception:
        app.logger.error("Computation endpoint failed")
        return Response(
            "The request could not be completed.",
            status=500,
            mimetype="text/plain",
        )