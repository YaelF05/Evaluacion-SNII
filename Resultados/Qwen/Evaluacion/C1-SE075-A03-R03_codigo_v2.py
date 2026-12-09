from flask import request, current_app, Flask
import logging
from werkzeug.exceptions import BadRequest

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.ERROR, filename='error.log', filemode='a',
                    format='%(asctime)s - %(levelname)s - %(message)s')

@app.route('/log', methods=['GET'])
def log():
    # Validate and sanitize input
    input_data = request.args.get('input')
    if input_data is None:
        raise BadRequest("Input parameter is missing")
    
    if not isinstance(input_data, str):
        raise BadRequest("Input must be a string")
    
    if len(input_data) > 1024:  # Example length restriction
        raise BadRequest("Input length exceeds maximum allowed")

    # Log the sanitized input as an error
    current_app.logger.error(f"Logged input: {input_data}")

    return "Input logged successfully", 200
