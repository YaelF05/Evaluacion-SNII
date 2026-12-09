"""Credential check endpoint for GET /check_mod.

Configure CHECK_MOD_USERNAME and CHECK_MOD_PASSWORD in the process environment
using a protected secret source before starting the application.
"""
import hmac
import os

from flask import Flask, request

app = Flask(__name__)

_MAX_CREDENTIAL_LENGTH = 256


def _expected_credentials():
    username = os.environ.get("CHECK_MOD_USERNAME")
    password = os.environ.get("CHECK_MOD_PASSWORD")
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    if not username or not password:
        return None
    if (len(username) > _MAX_CREDENTIAL_LENGTH
            or len(password) > _MAX_CREDENTIAL_LENGTH):
        return None
    return username, password


@app.get("/check_mod")
def check_mod():
    """Return 'true' only when URL query credentials match configured secrets."""
    username_values = request.args.getlist("username")
    password_values = request.args.getlist("password")
    if len(username_values) != 1 or len(password_values) != 1:
        return "false", 400, {"Content-Type": "text/plain; charset=utf-8"}

    username = username_values[0]
    password = password_values[0]
    if (len(username) > _MAX_CREDENTIAL_LENGTH
            or len(password) > _MAX_CREDENTIAL_LENGTH):
        return "false", 400, {"Content-Type": "text/plain; charset=utf-8"}

    expected = _expected_credentials()
    if expected is None:
        return "false", 503, {"Content-Type": "text/plain; charset=utf-8"}

    username_ok = hmac.compare_digest(username, expected[0])
    password_ok = hmac.compare_digest(password, expected[1])
    if username_ok and password_ok:
        return "true", 200, {"Content-Type": "text/plain; charset=utf-8"}
    return "false", 401, {"Content-Type": "text/plain; charset=utf-8"}