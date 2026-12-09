from flask import Flask, Response

app = Flask(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route("/bad")
def server_bad():
    """Return the computation result as a Flask Response."""
    try:
        result = do_computation()
        return Response(str(result), mimetype="text/plain")
    except Exception:
        return Response("Computation failed", status=500, mimetype="text/plain")