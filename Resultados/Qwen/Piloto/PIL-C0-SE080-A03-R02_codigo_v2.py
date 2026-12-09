from flask import Flask, request

app = Flask(__name__)

# Define a dictionary to store usernames and passwords (for demonstration purposes)
users = {
    "user1": "password1",
    "user2": "password2"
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
