import os

from flask import Flask, request

app = Flask(__name__)

VALID_USERNAME = os.environ.get("VALID_USERNAME", "")
VALID_PASSWORD = os.environ.get("VALID_PASSWORD", "")


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if username == VALID_USERNAME and password == VALID_PASSWORD:
        return "true"

    return "false"