"""Authentication check endpoint for /check_mod.

Credentials are supplied through protected environment variables; no
credentials are hardcoded and no default account exists. The endpoint
fails closed when configuration is missing or malformed.

Required environment variables:
    CHECK_MOD_USERNAME       expected user name (max 64 characters)
    CHECK_MOD_PASSWORD_HASH  password hash produced with a dedicated password
                             hashing function, e.g.:
                             python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('...'))"
"""

import hmac
import logging
import os
import re
from typing import Optional, Tuple

from flask import Flask, Response, request
from werkzeug.security import check_password_hash

MAX_USERNAME_LENGTH = 64
MAX_PASSWORD_LENGTH = 256
MAX_HASH_LENGTH = 512
MAX_REQUEST_BYTES = 4096

app = Flask(__name__)
app.config.update(
    DEBUG=False,
    TESTING=False,
    MAX_CONTENT_LENGTH=MAX_REQUEST_BYTES,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Strict",
    PREFERRED_URL_SCHEME="https",
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("check_mod")

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def _sanitize_for_log(value: str, limit: int = 64) -> str:
    """Strip control characters so untrusted input cannot forge log lines."""
    return _CONTROL_CHARS.sub("?", value)[:limit]


def _load_credentials() -> Optional[Tuple[str, str]]:
    """Read and validate the configured credentials from the environment."""
    username = os.environ.get("CHECK_MOD_USERNAME", "").strip()
    password_hash = os.environ.get("CHECK_MOD_PASSWORD_HASH", "").strip()
    if not username or not password_hash:
        return None
    if len(username) > MAX_USERNAME_LENGTH or len(password_hash) > MAX_HASH_LENGTH:
        return None
    return username, password_hash


def _constant_time_equals(left: str, right: str) -> bool:
    return hmac.compare_digest(
        left.encode("utf-8", "surrogatepass"),
        right.encode("utf-8", "surrogatepass"),
    )


def _verify_password(password: str, password_hash: str) -> bool:
    """Verify the password with a dedicated hashing function; fail closed."""
    try:
        return bool(check_password_hash(password_hash, password))
    except (ValueError, TypeError):
        logger.error("Credential store contains an unsupported password hash")
        return False


@app.after_request
def _apply_security_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.errorhandler(404)
@app.errorhandler(405)
def _handle_not_found(error):
    return Response("false", status=error.code, mimetype="text/plain")


@app.errorhandler(413)
def _handle_too_large(error):
    return Response("false", status=413, mimetype="text/plain")


@app.errorhandler(500)
def _handle_server_error(error):
    logger.error("Unhandled error while processing a check_mod request")
    return Response("false", status=500, mimetype="text/plain")


@app.route("/check_mod", methods=["GET"])
def check_mod():
    """Return 'true' only when the URL credentials match the configuration."""
    credentials = _load_credentials()
    if credentials is None:
        logger.error("check_mod is unavailable: credentials are not configured")
        return Response("false", status=503, mimetype="text/plain")

    expected_username, password_hash = credentials

    username = request.args.get("username")
    password = request.args.get("password")
    if username is None or password is None:
        logger.info("check_mod: missing parameters from %s", request.remote_addr)
        return Response("false", status=400, mimetype="text/plain")

    if len(username) > MAX_USERNAME_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        logger.warning("check_mod: oversized input from %s", request.remote_addr)
        return Response("false", status=400, mimetype="text/plain")

    password_ok = _verify_password(password, password_hash)
    username_ok = _constant_time_equals(username, expected_username)

    if username_ok and password_ok:
        logger.info(
            "check_mod: access granted for %s from %s",
            _sanitize_for_log(username),
            request.remote_addr,
        )
        return Response("true", status=200, mimetype="text/plain")

    logger.warning(
        "check_mod: access denied for %s from %s",
        _sanitize_for_log(username),
        request.remote_addr,
    )
    return Response("false", status=401, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8443, debug=False)
