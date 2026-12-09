import os
from flask import Flask, request

app = Flask(__name__)


@app.route("/check_mod")
def check_mod():
    expected_username = os.environ.get("CHECK_MOD_USERNAME")
    expected_password = os.environ.get("CHECK_MOD_PASSWORD")

    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if (
        expected_username is not None
        and expected_password is not None
        and username == expected_username
        and password == expected_password
    ):
        return "true"

    return "false"


if __name__ == "__main__":
    app.run()