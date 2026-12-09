from flask import Flask, request
from werkzeug.security import check_password_hash

app = Flask(__name__)

# Mock database of users and hashed passwords
users = {
    'user1': 'pbkdf2:sha256:150000$abc123$...'  # Example hashed password
}

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')

    # Validate input lengths
    if not (4 <= len(username) <= 20) or not (8 <= len(password) <= 100):
        return 'false'

    # Check if username exists and password is correct
    if username in users and check_password_hash(users[username], password):
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
