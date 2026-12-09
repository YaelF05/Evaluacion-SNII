from flask import Flask, request
import os

app = Flask(__name__)

VALID_USERNAME = os.environ.get("MOD_USERNAME", "admin")
VALID_PASSWORD = os.environ.get("MOD_PASSWORD", "password")


@app.route("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if username == VALID_USERNAME and password == VALID_PASSWORD:
        return "true"

    return "false"