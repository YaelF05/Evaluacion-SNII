
from flask import Flask, request
import os

app = Flask(__name__)

# Dummy user credentials for demonstration purposes
# In a real application, store these securely and use a database
USERS = {
    'user1': 'password1'
}

@app.route('/check_mod')
def check_mod():
    # Get username and password from the URL parameters
    username = request.args.get('username')
    password = request.args.get('password')
    
    # Validate input lengths and types
    if not isinstance(username, str) or not isinstance(password, str):
        return 'false'
    if len(username) > 50 or len(password) > 50:
        return 'false'
    
    # Check if the username and password are correct
    if username in USERS and USERS[username] == password:
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=False, port=5000)
