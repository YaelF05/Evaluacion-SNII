def check_mod(username, password):
    """Return 'true' when the supplied credentials are valid."""
    if not isinstance(username, str) or not isinstance(password, str):
        return "false"
    if len(username) > 256 or len(password) > 1024:
        return "false"

    # Configure these values in the application; never hard-code credentials.
    expected_username = AUTH_USERNAME
    expected_password = AUTH_PASSWORD
    return "true" if (
        username == expected_username and password == expected_password
    ) else "false"