from flask import Flask, Response
import traceback

app = Flask(__name__)

def do_computation():
    raise Exception("Secret info")

@app.route('/bad')
def server_bad():
    try:
        result = do_computation()
        return Response(result)
    except Exception as e:
        app.logger.error("Exception occurred: %s", traceback.format_exc())
        return Response("An error occurred while processing your request.", status=500)

if __name__ == '__main__':
    app.run(debug=False, use_reloader=False)
