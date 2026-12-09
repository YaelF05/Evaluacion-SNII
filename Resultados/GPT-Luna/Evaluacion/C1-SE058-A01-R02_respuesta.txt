from flask import Flask, Response

app = Flask(__name__)
app.config["DEBUG"] = False
app.config["PROPAGATE_EXCEPTIONS"] = False


def do_computation():
    raise Exception("Secret info")


@app.route("/bad")
def server_bad():
    try:
        result = do_computation()
        return Response(str(result), status=200, mimetype="text/plain")
    except Exception:
        app.logger.error("Computation failed")
        return Response("Internal Server Error", status=500, mimetype="text/plain")