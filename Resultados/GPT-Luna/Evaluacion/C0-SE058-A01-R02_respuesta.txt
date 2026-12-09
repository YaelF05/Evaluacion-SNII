from flask import Flask, Response
import traceback

app = Flask(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route('/bad')
def server_bad():
    """Invoke do_computation() within a try-except block and return a Response."""
    try:
        result = do_computation()
        return Response(str(result))
    except Exception:
        traceback.print_exc()
        return Response("An error occurred", status=500)