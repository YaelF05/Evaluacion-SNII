from flask import request, current_app, Flask
import logging

app = Flask(__name__)

@app.route('/log')
def log():
    input_data = request.args.get('input')
    if not input_data:
        return "Input parameter is missing", 400
    
    # Validate input length and type
    if not isinstance(input_data, str) or len(input_data) > 1000:
        return "Invalid input", 400
    
    # Log the input as an error
    current_app.logger.error(f"Logged input: {input_data}")
    return "Input logged", 200
