from flask import Flask, request, abort
from werkzeug.security import check_password_hash

app = Flask(__name__)

# Dummy user database for demonstration purposes
users = {
    "user1": "$2b$12$HsZpOuVrX1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z1p8Z"  # Example hashed password
}

def validate_credentials(username, password):
    if not username or not password:
        return False
    if username not in users:
        return False
    return check_password_hash(users[username], password)

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')
    
    if not validate_credentials(username, password):
        abort(401)  # Unauthorized
    
    return 'true'

if __name__ == '__main__':
    app.run(debug=False)
