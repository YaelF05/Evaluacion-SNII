def check_mod():
    """Return 'true' when the URL credentials match configured credentials."""
    from flask import request, current_app
    import hmac

    username = request.args.get("username", "")
    password = request.args.get("password", "")

    if len(username) > 256 or len(password) > 1024:
        return "false"

    expected_username = current_app.config.get("MOD_USERNAME")
    expected_password = current_app.config.get("MOD_PASSWORD")

    if not isinstance(expected_username, str) or not isinstance(expected_password, str):
        return "false"

    if hmac.compare_digest(username, expected_username) and hmac.compare_digest(password, expected_password):
        return "true"
    return "false"