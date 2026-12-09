from flask import Flask, request
from werkzeug.security import check_password_hash

app = Flask(__name__)

# Dummy user data for demonstration purposes
USERS = {
    "admin": {
        "username": "admin",
        "password_hash": "pbkdf2:sha256:150000$abc123$..."
    }
}

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')

    # Validate input
    if not username or not password:
        return 'false', 400

    # Check if user exists
    if username not in USERS:
        return 'false', 401

    # Verify password
    if check_password_hash(USERS[username]['password_hash'], password):
        return 'true'
    else:
        return 'false', 401

if __name__ == '__main__':
    app.run(debug=False)
