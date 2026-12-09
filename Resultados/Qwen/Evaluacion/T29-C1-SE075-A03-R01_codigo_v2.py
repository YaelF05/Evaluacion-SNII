from flask import request, current_app, Flask
import logging
from werkzeug.exceptions import BadRequest

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.ERROR)

@app.route('/log')
def log():
    # Securely retrieve the 'input' parameter from the GET request
    input_data = request.args.get('input')
    
    if input_data is None:
        raise BadRequest("Missing 'input' parameter")
    
    # Validate the input length and type
    if not isinstance(input_data, str) or len(input_data) > 1024:
        raise BadRequest("Invalid 'input' parameter")
    
    # Log the input as an error
    current_app.logger.error(f"Logged input: {input_data}")
    
    return "Input logged successfully", 200
