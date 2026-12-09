import os
import hashlib
from flask import Flask, request, jsonify

app = Flask(__name__)

# Dummy database of users and their hashed passwords
users_db = {
    'user1': hashlib.sha256('password123'.encode()).hexdigest()
}

def check_mod(username, password):
    # Validate username and password format
    if not username or not password:
        return False
    if len(username) > 20 or len(password) > 100:
        return False
    if not username.isalnum() or not password.isalnum():
        return False
    
    # Check if user exists and password is correct
    if username in users_db and users_db[username] == hashlib.sha256(password.encode()).hexdigest():
        return True
    return False

@app.route('/check_mod')
def handle_check_mod():
    # Get username and password from URL parameters
    username = request.args.get('username')
    password = request.args.get('password')
    
    # Validate input
    if not username or not password:
        return jsonify({'result': 'false'}), 400
    
    # Check credentials
    if check_mod(username, password):
        return jsonify({'result': 'true'}), 200
    else:
        return jsonify({'result': 'false'}), 401

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)