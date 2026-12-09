from flask import Flask, request

app = Flask(__name__)

# Dummy user database for demonstration purposes
users = {
    "admin": "password123",
    "user": "pass123"
}

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')
    
    if username in users and users[username] == password:
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=True)
