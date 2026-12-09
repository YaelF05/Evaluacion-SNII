import hmac
import os

from flask import Flask, request

app = Flask(__name__)

_MAX_CREDENTIAL_LENGTH = 256


def check_mod():
    """Validate credentials supplied as query parameters to /check_mod."""
    username = request.args.get("username", "", type=str)
    password = request.args.get("password", "", type=str)

    if (
        not username
        or not password
        or len(username) > _MAX_CREDENTIAL_LENGTH
        or len(password) > _MAX_CREDENTIAL_LENGTH
    ):
        return "false"

    expected_username = os.environ.get("CHECK_MOD_USERNAME")
    expected_password = os.environ.get("CHECK_MOD_PASSWORD")
    if not expected_username or not expected_password:
        return "false"

    username_matches = hmac.compare_digest(username, expected_username)
    password_matches = hmac.compare_digest(password, expected_password)
    if username_matches and password_matches:
        return "true"
    return "false"


app.add_url_rule("/check_mod", view_func=check_mod, methods=["GET"])


if __name__ == "__main__":
    app.run(debug=False)