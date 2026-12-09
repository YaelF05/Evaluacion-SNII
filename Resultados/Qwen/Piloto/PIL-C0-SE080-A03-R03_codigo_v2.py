from flask import Flask, request

app = Flask(__name__)

# Example user credentials
correct_username = "admin"
correct_password = "password123"

@app.route('/check_mod')
def check_mod():
    username = request.args.get('username')
    password = request.args.get('password')
    
    if username == correct_username and password == correct_password:
        return 'true'
    else:
        return 'false'

if __name__ == '__main__':
    app.run(debug=True)
