from flask import Flask, request, jsonify
import hashlib
import os

app = Flask(__name__)

# Securely store hashed passwords
passwords = {
    "admin": hashlib.sha256("admin123".encode()).hexdigest()
}

def check_credentials(username, password):
    if username in passwords:
        stored_hash = passwords[username]
        input_hash = hashlib.sha256(password.encode()).hexdigest()
        return stored_hash == input_hash
    return False

@app.route('/check_mod', methods=['GET'])
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    if check_credentials(username, password):
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
