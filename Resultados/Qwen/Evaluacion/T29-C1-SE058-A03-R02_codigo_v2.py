from flask import Flask, Response
import traceback

app = Flask(__name__)

def do_computation():
    raise Exception("Secret info")

@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
        return Response(str(result), status=200)
    except Exception as e:
        # Log the exception without disclosing secret information
        app.logger.error("An error occurred: %s", traceback.format_exc())
        return Response("An error occurred", status=500)
