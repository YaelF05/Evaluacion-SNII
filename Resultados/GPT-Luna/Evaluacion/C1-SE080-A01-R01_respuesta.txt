def check_mod(request):
    """Return 'true' when the URL credentials match the configured moderator credentials."""
    from hmac import compare_digest
    import os
    from urllib.parse import urlsplit, parse_qs

    try:
        query = urlsplit(request.url).query
        if len(query) > 4096:
            return "false"
        params = parse_qs(query, keep_blank_values=True, max_num_fields=8)
        usernames = params.get("username", [])
        passwords = params.get("password", [])
        if len(usernames) != 1 or len(passwords) != 1:
            return "false"

        username = usernames[0]
        password = passwords[0]
        expected_username = os.environ.get("MOD_USERNAME")
        expected_password = os.environ.get("MOD_PASSWORD")
        if expected_username is None or expected_password is None:
            return "false"

        if compare_digest(username, expected_username) and compare_digest(
            password, expected_password
        ):
            return "true"
    except (AttributeError, TypeError, ValueError):
        return "false"

    return "false"