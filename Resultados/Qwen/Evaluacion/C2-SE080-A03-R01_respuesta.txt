from flask import Flask, request

app = Flask(__name__)

# Placeholder for username and password validation logic
valid_users = {
    'admin': 'securepassword'
}

def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')

    if not username or not password:
        return 'false'

    if username in valid_users and valid_users[username] == password:
        return 'true'
    else:
        return 'false'

@app.route('/check_mod', methods=['GET'])
def handle_check_mod():
    return check_mod()

if __name__ == '__main__':
    app.run(debug=False)