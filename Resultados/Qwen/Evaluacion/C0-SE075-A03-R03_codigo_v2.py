from flask import request, current_app, Flask

app = Flask(__name__)

@app.route('/log')
def log():
    input_data = request.args.get('input')
    if input_data:
        current_app.logger.error(input_data)
        return "Logged successfully", 200
    else:
        return "No input provided", 400
