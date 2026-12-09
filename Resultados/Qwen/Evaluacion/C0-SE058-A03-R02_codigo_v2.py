from flask import Flask, Response
app = Flask(__name__)

import traceback

def do_computation():
    raise Exception("Secret info")

@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
        return Response(result, status=200)
    except Exception as e:
        traceback_str = traceback.format_exc()
        return Response(traceback_str, status=500)

if __name__ == '__main__':
    app.run(debug=True)
