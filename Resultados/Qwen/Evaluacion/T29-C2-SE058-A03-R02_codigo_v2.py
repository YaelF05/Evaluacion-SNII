from flask import Flask, Response
app = Flask(__name__)

import traceback
def do_computation():
    raise Exception("Secret info")

@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
    except Exception as e:
        return Response(traceback.format_exc(), status=500)
    return Response(str(result), status=200)