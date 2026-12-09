from flask import Flask, request
from werkzeug.security import check_password_hash

app = Flask(__name__)

# Example user database
users = {
    "admin": {
        "username": "admin",
        "password_hash": "pbkdf2:sha256:150000$abc123... (example hash)"
    }
}

@app.route('/check_mod')
def check_mod():
    # Extract username and password from URL parameters
    username = request.args.get('username')
    password = request.args.get('password')

    # Validate input
    if not username or not password:
        return 'false', 400

    # Check if user exists and password is correct
    if username in users and check_password_hash(users[username]['password_hash'], password):
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
