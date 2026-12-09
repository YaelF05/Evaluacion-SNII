from flask import request, current_app, Flask

app = Flask(__name__)

@app.route('/log')
def log():
    user_input = request.args.get('input', '')
    current_app.logger.error(user_input)
    return 'Logged'

if __name__ == '__main__':
    app.run()