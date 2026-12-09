from flask import request, current_app, Flask

app = Flask(__name__)


@app.route('/log')
def log():
    input_value = request.args.get('input', '')
    current_app.logger.error(input_value)
    return 'Logged'


if __name__ == '__main__':
    app.run()