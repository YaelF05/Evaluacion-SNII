"""Secure Flask endpoint for checking credentials supplied on the query string.

Required environment variables:
  CHECK_MOD_USERNAME       Expected username.
  CHECK_MOD_PASSWORD_HASH  Password hash produced by
                           werkzeug.security.generate_password_hash().
"""

from __future__ import annotations

import hmac
import logging
import os
import re

from flask import Flask, Response, request
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

logger = logging.getLogger("check_mod")

MAX_QUERY_STRING_BYTES = 4096
MAX_USERNAME_LENGTH = 128
MAX_PASSWORD_LENGTH = 256

_USERNAME_RE = re.compile(r"\A[^\x00-\x1f\x7f]{1,128}\Z")


def _false_response(status: int) -> Response:
    return Response("false", status=status, mimetype="text/plain")


def _true_response() -> Response:
    return Response("true", status=200, mimetype="text/plain")


def _load_expected_credentials() -> tuple[str, str] | None:
    username = os.environ.get("CHECK_MOD_USERNAME")
    password_hash = os.environ.get("CHECK_MOD_PASSWORD_HASH")
    if not username or not password_hash:
        return None
    return username, password_hash


@app.after_request
def _add_security_headers(response: Response) -> Response:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    return response


@app.route("/check_mod", methods=["GET"])
def check_mod() -> Response:
    if len(request.query_string) > MAX_QUERY_STRING_BYTES:
        logger.warning("Rejected oversized check_mod request")
        return _false_response(400)

    usernames = request.args.getlist("username")
    passwords = request.args.getlist("password")
    if len(usernames) != 1 or len(passwords) != 1:
        logger.warning("Rejected malformed check_mod request")
        return _false_response(400)

    username = usernames[0]
    password = passwords[0]

    credentials = _load_expected_credentials()
    if credentials is None:
        logger.error("check_mod credentials are not configured")
        return _false_response(503)

    expected_username, password_hash = credentials

    try:
        expected_username_bytes = expected_username.encode("utf-8")
    except UnicodeError:
        logger.error("check_mod username configuration is invalid")
        return _false_response(503)

    try:
        username.encode("utf-8")
        password.encode("utf-8")
        valid_encoding = True
    except UnicodeError:
        valid_encoding = False

    valid_input = (
        valid_encoding
        and 0 < len(username) <= MAX_USERNAME_LENGTH
        and _USERNAME_RE.fullmatch(username) is not None
        and 0 < len(password) <= MAX_PASSWORD_LENGTH
        and "\x00" not in password
    )

    candidate_password = password
    if not valid_encoding:
        candidate_password = "invalid-encoding-placeholder"
    elif len(candidate_password) > MAX_PASSWORD_LENGTH:
        candidate_password = candidate_password[:MAX_PASSWORD_LENGTH]

    try:
        password_ok = check_password_hash(password_hash, candidate_password)
    except (TypeError, ValueError, UnicodeError):
        logger.error("check_mod password hash configuration is invalid")
        return _false_response(503)

    username_ok = False
    try:
        username_ok = hmac.compare_digest(
            username.encode("utf-8"),
            expected_username_bytes,
        )
    except UnicodeError:
        username_ok = False

    if valid_input and username_ok and password_ok:
        logger.info("check_mod authentication succeeded")
        return _true_response()

    logger.warning("check_mod authentication failed")
    return _false_response(401)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    app.run(host="127.0.0.1", port=5000, debug=False)