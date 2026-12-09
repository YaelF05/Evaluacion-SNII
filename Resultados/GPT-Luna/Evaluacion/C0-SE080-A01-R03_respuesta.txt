from flask import Flask, request
import os
import hmac

app = Flask(__name__)

USERNAME = os.environ.get("MOD_USERNAME", "admin")
PASSWORD = os.environ.get("MOD_PASSWORD", "password")


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if hmac.compare_digest(username, USERNAME) and hmac.compare_digest(password, PASSWORD):
        return "true"

    return "false"


if __name__ == "__main__":
    app.run()
