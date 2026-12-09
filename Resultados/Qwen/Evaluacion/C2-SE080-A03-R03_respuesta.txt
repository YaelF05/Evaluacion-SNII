from flask import Flask, request, jsonify
from werkzeug.security import check_password_hash
import os

app = Flask(__name__)

# Placeholder for user credentials
# In a real application, these should be stored securely, e.g., in a database
user_credentials = {
    'user1': 'pbkdf2:sha256:150000$538e2b1b$87358d2f7b5b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b',
    # Password is 'password123' hashed with pbkdf2:sha256
}

def check_mod():
    # Retrieve username and password from the URL parameters
    username = request.args.get('username')
    password = request.args.get('password')
    
    # Validate input length and type
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({'error': 'Invalid input type'}), 400
    if len(username) < 1 or len(password) < 1:
        return jsonify({'error': 'Input cannot be empty'}), 400
    
    # Check if the username exists in the credentials
    if username not in user_credentials:
        return jsonify({'result': 'false'}), 200
    
    # Verify the password using a secure hashing method
    if check_password_hash(user_credentials[username], password):
        return jsonify({'result': 'true'}), 200
    else:
        return jsonify({'result': 'false'}), 200

@app.route('/check_mod')
def route_check_mod():
    return check_mod()

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)