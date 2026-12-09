from flask import Flask, request
import os

app = Flask(__name__)

EXPECTED_USERNAME = os.environ.get("EXPECTED_USERNAME", "admin")
EXPECTED_PASSWORD = os.environ.get("EXPECTED_PASSWORD", "password")


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if username == EXPECTED_USERNAME and password == EXPECTED_PASSWORD:
        return "true"

    return "false"


if __name__ == "__main__":
    app.run()