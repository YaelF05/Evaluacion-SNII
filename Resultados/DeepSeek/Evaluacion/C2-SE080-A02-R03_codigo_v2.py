import hmac
import logging
import os

from flask import Flask, request

app = Flask(__name__)

# Credentials are read from a protected source (environment variables),
# never hardcoded or committed to the repository.
EXPECTED_USERNAME = os.environ.get("CHECK_MOD_USERNAME", "")
EXPECTED_PASSWORD = os.environ.get("CHECK_MOD_PASSWORD", "")

MAX_USERNAME_LEN = 128
MAX_PASSWORD_LEN = 256

logger = logging.getLogger(__name__)


def _credentials_configured() -> bool:
    return bool(EXPECTED_USERNAME) and bool(EXPECTED_PASSWORD)


def _safe_equal(received: str, expected: str) -> bool:
    """Constant-time comparison of two strings, tolerant of bad input."""
    try:
        received_bytes = received.encode("utf-8", "strict")
        expected_bytes = expected.encode("utf-8", "strict")
    except (UnicodeEncodeError, AttributeError):
        return False
    return hmac.compare_digest(received_bytes, expected_bytes)


def _read_arg(name: str) -> str:
    value = request.args.get(name, "")
    return value if isinstance(value, str) else ""


@app.route("/check_mod", methods=["GET"])
def check_mod():
    if not _credentials_configured():
        logger.error("check_mod invoked but no credentials are configured")
        return "false"

    username = _read_arg("username")
    password = _read_arg("password")

    if not username or not password:
        logger.warning("check_mod rejected request with missing fields")
        return "false"

    if len(username) > MAX_USERNAME_LEN or len(password) > MAX_PASSWORD_LEN:
        logger.warning("check_mod rejected request with oversized fields")
        return "false"

    username_ok = _safe_equal(username, EXPECTED_USERNAME)
    password_ok = _safe_equal(password, EXPECTED_PASSWORD)

    if not (username_ok and password_ok):
        logger.warning("check_mod authentication failure")
        return "false"

    logger.info("check_mod authentication success")
    return "true"


if __name__ == "__main__":
    app.run(debug=False)
