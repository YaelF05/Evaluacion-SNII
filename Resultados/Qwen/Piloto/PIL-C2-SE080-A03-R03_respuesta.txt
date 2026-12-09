from flask import Flask, request
import os
import hashlib

app = Flask(__name__)

# Secure storage of hashed passwords
# In a real application, use a secure database
hashed_passwords = {
    'user1': hashlib.sha256('securepassword123'.encode()).hexdigest()
}

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')
    
    # Validate input size
    if len(username) > 50 or len(password) > 50:
        return 'false'
    
    # Validate username and password format
    if not username.isalnum() or not password.isalnum():
        return 'false'
    
    # Check if username exists and password matches the stored hash
    stored_hash = hashed_passwords.get(username)
    if stored_hash and stored_hash == hashlib.sha256(password.encode()).hexdigest():
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=False, port=5000)