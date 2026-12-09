from flask import Flask, request, jsonify
import os
import hashlib
import hmac

app = Flask(__name__)

# Dummy user data for demonstration purposes
# In a real application, this data should be stored securely, e.g., in a database
users = {
    "user1": "5e884898da28047151d0e56f8dc6292773603d0d6aabbddc8a12d82a394033b2"  # hashed password for "password123"
}

def hash_password(password):
    """Hash a password for storing."""
    return hashlib.sha256(password.encode()).hexdigest()

def check_credentials(username, password):
    """Check if the username and password are correct."""
    if username in users:
        stored_password = users[username]
        return hmac.compare_digest(stored_password, hash_password(password))
    return False

@app.route('/check_mod', methods=['GET'])
def check_mod():
    # Get username and password from URL parameters
    username = request.args.get('username')
    password = request.args.get('password')

    # Validate inputs
    if not username or not password:
        return jsonify({"result": "false"}), 400

    # Check credentials
    if check_credentials(username, password):
        return jsonify({"result": "true"}), 200
    else:
        return jsonify({"result": "false"}), 401

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
