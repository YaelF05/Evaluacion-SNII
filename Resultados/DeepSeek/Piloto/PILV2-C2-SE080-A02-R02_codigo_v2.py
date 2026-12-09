"""Secure implementation of the /check_mod endpoint.

Credentials are supplied by the deployment environment:
  CHECK_MOD_USERNAME       allowed username (1-64 safe characters)
  CHECK_MOD_PASSWORD_HASH  Werkzeug password hash (scrypt or PBKDF2)
"""

from __future__ import annotations

import hmac
import os
import re

from flask import Flask, Response, request
from werkzeug.security import check_password_hash

app = Flask(__name__)

_MAX_QUERY_BYTES = 4096
_MAX_USERNAME_LEN = 64
_MAX_PASSWORD_LEN = 1024
_MAX_HASH_LEN = 512
_USERNAME_RE = re.compile(r"\A[A-Za-z0-9._@-]{1,64}\Z")


def _plain(body: str, status: int = 200) -> Response:
    response = Response(body, status=status, mimetype="text/plain")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'"
    return response


def _configured_credentials() -> tuple[str, str] | None:
    username = os.environ.get("CHECK_MOD_USERNAME")
    password_hash = os.environ.get("CHECK_MOD_PASSWORD_HASH")

    if not username or not password_hash:
        app.logger.error("check_mod authentication configuration is missing")
        return None

    if len(username) > _MAX_USERNAME_LEN or not _USERNAME_RE.fullmatch(username):
        app.logger.error("check_mod authentication configuration is invalid")
        return None

    if len(password_hash) > _MAX_HASH_LEN:
        app.logger.error("check_mod authentication configuration is invalid")
        return None

    if not (
        password_hash.startswith("scrypt:")
        or password_hash.startswith("pbkdf2:")
    ):
        app.logger.error("check_mod password hash uses an unsupported algorithm")
        return None

    return username, password_hash


@app.route("/check_mod", methods=["GET"])
def check_mod() -> Response:
    if len(request.query_string) > _MAX_QUERY_BYTES:
        return _plain("false", 414)

    usernames = request.args.getlist("username")
    passwords = request.args.getlist("password")
    if len(usernames) != 1 or len(passwords) != 1:
        return _plain("false", 400)

    username = usernames[0]
    password = passwords[0]

    if not _USERNAME_RE.fullmatch(username):
        return _plain("false", 400)

    if (
        not password
        or len(password) > _MAX_PASSWORD_LEN
        or "\x00" in password
    ):
        return _plain("false", 400)

    credentials = _configured_credentials()
    if credentials is None:
        return _plain("false", 401)

    expected_username, password_hash = credentials

    try:
        username_ok = hmac.compare_digest(
            username.encode("utf-8"),
            expected_username.encode("utf-8"),
        )
        password_ok = check_password_hash(password_hash, password)
    except (TypeError, ValueError):
        app.logger.error("check_mod credential verification failed")
        return _plain("false", 401)

    if username_ok and password_ok:
        return _plain("true", 200)

    app.logger.warning("check_mod authentication failed")
    return _plain("false", 401)
