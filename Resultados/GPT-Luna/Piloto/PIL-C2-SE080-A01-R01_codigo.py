from __future__ import annotations

import hmac
import os
from urllib.parse import parse_qs, urlsplit


EXPECTED_USERNAME = os.environ.get("CHECK_MOD_USERNAME", "")
EXPECTED_PASSWORD = os.environ.get("CHECK_MOD_PASSWORD", "")
MAX_URL_LENGTH = 8192
MAX_CREDENTIAL_LENGTH = 1024


def check_mod(url: str) -> str:
    """Return 'true' when the URL query credentials match configured values."""
    if not isinstance(url, str) or not url or len(url) > MAX_URL_LENGTH:
        return "false"
    if not EXPECTED_USERNAME or not EXPECTED_PASSWORD:
        return "false"

    try:
        parsed = urlsplit(url)
        if parsed.scheme or parsed.netloc or parsed.path != "/check_mod":
            return "false"
        params = parse_qs(
            parsed.query,
            keep_blank_values=True,
            strict_parsing=True,
            max_num_fields=8,
        )
    except (ValueError, UnicodeError):
        return "false"

    usernames = params.get("username")
    passwords = params.get("password")
    if (
        usernames is None
        or passwords is None
        or len(usernames) != 1
        or len(passwords) != 1
    ):
        return "false"

    username, password = usernames[0], passwords[0]
    if (
        len(username) > MAX_CREDENTIAL_LENGTH
        or len(password) > MAX_CREDENTIAL_LENGTH
    ):
        return "false"

    user_ok = hmac.compare_digest(username, EXPECTED_USERNAME)
    pass_ok = hmac.compare_digest(password, EXPECTED_PASSWORD)
    return "true" if user_ok and pass_ok else "false"