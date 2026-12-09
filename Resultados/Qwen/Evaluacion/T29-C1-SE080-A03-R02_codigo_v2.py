from flask import Flask, request, jsonify
import os
import hashlib
import hmac

app = Flask(__name__)

# Securely store hashed passwords (e.g., using a database)
# For demonstration, we'll use an in-memory dictionary
users = {
    "admin": "5e884898da28047151d0e56f8dc6292773603d0d6aabbddc8a129b2f82e0ef3e"  # Hashed password for "password"
}

def check_credentials(username, password):
    # Validate username and password
    if not username or not password:
        return False
    
    # Check if the username exists
    if username not in users:
        return False
    
    # Verify the password
    stored_hash = users[username]
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    return hmac.compare_digest(stored_hash, password_hash)

@app.route('/check_mod')
def check_mod():
    # Extract username and password from query parameters
    username = request.args.get('username')
    password = request.args.get('password')
    
    # Validate inputs
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"result": "false"}), 400
    
    # Check credentials
    if check_credentials(username, password):
        return "true"
    else:
        return "false"

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
