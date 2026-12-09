from flask import Flask, request

app = Flask(__name__)

# Configure these values through the deployment environment or a secret manager.
# A production application should store password hashes and verify them with a
# dedicated password hashing library.
app.config["MOD_USERNAME"] = ""
app.config["MOD_PASSWORD"] = ""


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    expected_username = app.config["MOD_USERNAME"]
    expected_password = app.config["MOD_PASSWORD"]

    if not isinstance(username, str) or not isinstance(password, str):
        return "false", 400
    if len(username) > 256 or len(password) > 1024:
        return "false", 400
    if not expected_username or not expected_password:
        return "false", 503

    import hmac

    username_ok = hmac.compare_digest(username, expected_username)
    password_ok = hmac.compare_digest(password, expected_password)
    if username_ok and password_ok:
        return "true"

    return "false", 401


if __name__ == "__main__":
    app.run(debug=False)
