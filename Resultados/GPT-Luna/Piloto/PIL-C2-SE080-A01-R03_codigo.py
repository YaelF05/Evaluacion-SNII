import hmac
import os

from flask import Flask, request

app = Flask(__name__)


def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")
    expected_username = os.environ.get("MOD_USERNAME", "")
    expected_password = os.environ.get("MOD_PASSWORD", "")

    if (
        not username
        or not password
        or len(username) > 128
        or len(password) > 1024
        or not expected_username
        or not expected_password
    ):
        return "false"

    valid_username = hmac.compare_digest(username, expected_username)
    valid_password = hmac.compare_digest(password, expected_password)
    return "true" if valid_username and valid_password else "false"


app.add_url_rule("/check_mod", view_func=check_mod, methods=["GET"])