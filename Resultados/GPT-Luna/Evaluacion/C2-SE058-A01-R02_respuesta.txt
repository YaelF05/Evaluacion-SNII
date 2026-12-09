from flask import Flask, Response
import logging

app = Flask(__name__)

logger = logging.getLogger(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route("/bad", methods=["GET"])
def server_bad():
    try:
        result = do_computation()
    except Exception:
        logger.error("Computation failed")
        return Response("Internal Server Error", status=500, mimetype="text/plain")

    return Response(str(result), status=200, mimetype="text/plain")