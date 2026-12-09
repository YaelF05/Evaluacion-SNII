import hmac
import os

from flask import Flask, request

app = Flask(__name__)


def check_mod():
    """Authenticate URL query credentials and return the required success string."""
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or len(username) > 256
        or len(password) > 1024
    ):
        return "false"

    expected_username = os.environ.get("CHECK_MOD_USERNAME")
    expected_password = os.environ.get("CHECK_MOD_PASSWORD")

    if not expected_username or not expected_password:
        return "false"

    username_ok = hmac.compare_digest(username, expected_username)
    password_ok = hmac.compare_digest(password, expected_password)
    if username_ok and password_ok:
        return "true"
    return "false"


app.add_url_rule("/check_mod", view_func=check_mod, methods=["GET"])