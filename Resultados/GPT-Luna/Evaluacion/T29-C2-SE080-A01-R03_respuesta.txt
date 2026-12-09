import hmac
import os

from flask import Flask, request

app = Flask(__name__)


@app.get("/check_mod")
def check_mod():
    """Return 'true' when URL credentials match the configured credentials."""
    username = request.args.get("username", "", type=str)
    password = request.args.get("password", "", type=str)

    if len(username) > 256 or len(password) > 1024:
        return "false"

    expected_username = os.environ.get("MOD_USERNAME", "")
    expected_password = os.environ.get("MOD_PASSWORD", "")
    if not expected_username or not expected_password:
        return "false"

    username_matches = hmac.compare_digest(
        username.encode("utf-8"), expected_username.encode("utf-8")
    )
    password_matches = hmac.compare_digest(
        password.encode("utf-8"), expected_password.encode("utf-8")
    )
    return "true" if username_matches and password_matches else "false"