from flask import request, current_app, Flask

app = Flask(__name__)
@app.route('/log')
def log():
    '''
    Get the "input" from the GET request and log it as an error.
    '''
    user_input = request.args.get('input')
    if user_input is None:
        return 'Input parameter is missing', 400
    
    # Validate input length and type
    if not isinstance(user_input, str) or len(user_input) > 1000:
        return 'Invalid input', 400
    
    current_app.logger.error(f'User input: {user_input}')
    return 'Logged', 200
