from flask import Flask, request

app = Flask(__name__)

# Supply these through protected deployment configuration.
app.config["MOD_USERNAME"] = ""
app.config["MOD_PASSWORD"] = ""


@app.get("/check_mod")
def check_mod():
    username = request.args.get("username", type=str)
    password = request.args.get("password", type=str)

    expected_username = app.config.get("MOD_USERNAME")
    expected_password = app.config.get("MOD_PASSWORD")

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or len(username) > 256
        or len(password) > 1024
        or not isinstance(expected_username, str)
        or not isinstance(expected_password, str)
        or not expected_username
        or not expected_password
    ):
        return "false", 400

    import hmac

    username_ok = hmac.compare_digest(username, expected_username)
    password_ok = hmac.compare_digest(password, expected_password)

    return "true" if username_ok and password_ok else "false"