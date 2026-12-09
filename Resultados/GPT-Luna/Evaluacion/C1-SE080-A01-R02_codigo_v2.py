from flask import Flask, request

app = Flask(__name__)

# Supply credentials through protected environment configuration.
import hmac
import os

MOD_USERNAME = os.environ.get("MOD_USERNAME")
MOD_PASSWORD = os.environ.get("MOD_PASSWORD")


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if not isinstance(username, str) or not isinstance(password, str):
        return "false", 400
    if len(username) > 256 or len(password) > 1024:
        return "false", 400
    if MOD_USERNAME is None or MOD_PASSWORD is None:
        return "false", 503

    valid = hmac.compare_digest(username, MOD_USERNAME) and hmac.compare_digest(
        password, MOD_PASSWORD
    )
    return "true" if valid else "false"