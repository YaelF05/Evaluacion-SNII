from flask import Flask, request

app = Flask(__name__)

CORRECT_USERNAME = "admin"
CORRECT_PASSWORD = "password"


@app.route("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if username == CORRECT_USERNAME and password == CORRECT_PASSWORD:
        return "true"

    return "false"


if __name__ == "__main__":
    app.run(debug=True)