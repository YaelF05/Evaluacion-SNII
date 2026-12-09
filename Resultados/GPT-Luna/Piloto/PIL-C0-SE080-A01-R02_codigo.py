from flask import Flask, request
import hmac
import os

app = Flask(__name__)

EXPECTED_USERNAME = os.environ.get("MOD_USERNAME", "")
EXPECTED_PASSWORD = os.environ.get("MOD_PASSWORD", "")


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if (
        hmac.compare_digest(username, EXPECTED_USERNAME)
        and hmac.compare_digest(password, EXPECTED_PASSWORD)
    ):
        return "true"

    return "false"


if __name__ == "__main__":
    app.run()
