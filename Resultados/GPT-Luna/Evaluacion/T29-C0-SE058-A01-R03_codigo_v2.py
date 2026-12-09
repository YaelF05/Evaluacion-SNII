from flask import Flask, Response
import traceback

app = Flask(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route("/bad")
def server_bad():
    try:
        result = do_computation()
        return Response(str(result))
    except Exception:
        return Response(traceback.format_exc(), status=500)