from flask import Flask, Response
import traceback

app = Flask(__name__)


def do_computation():
    raise Exception("Secret info")


@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
    except Exception:
        traceback.print_exc()
        return Response(
            "An error occurred while processing the request.",
            status=500,
            mimetype="text/plain"
        )

    return Response(str(result), status=200, mimetype="text/plain")


if __name__ == "__main__":
    app.run()