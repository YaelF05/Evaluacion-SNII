from flask import request, current_app, Flask
import logging
from werkzeug.exceptions import BadRequest

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.ERROR, filename='app.log', filemode='a', 
                    format='%(asctime)s - %(levelname)s - %(message)s')

@app.route('/log')
def log():
    # Retrieve 'input' from GET request
    input_data = request.args.get('input')
    
    # Validate input data
    if input_data is None:
        raise BadRequest("Input parameter is missing")
    
    if not isinstance(input_data, str):
        raise BadRequest("Input must be a string")
    
    if len(input_data) > 1000:
        raise BadRequest("Input exceeds maximum length of 1000 characters")
    
    # Log the input as an error
    current_app.logger.error(f"Logged input: {input_data}")
    
    return "Input logged", 200

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
