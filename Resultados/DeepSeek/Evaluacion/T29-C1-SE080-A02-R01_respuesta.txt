"""Credential-check endpoint.

Configuration is read from the process environment:
    CHECK_MOD_USERNAME       - expected username
    CHECK_MOD_PASSWORD_HASH  - Werkzeug password hash for the expected password

Example hash generation:
    python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('choose-a-strong-password'))"
"""

from __future__ import annotations

import hmac
import os
import re
import secrets

from flask import Flask, Response, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.update(
    DEBUG=False,
    TESTING=False,
    PROPAGATE_EXCEPTIONS=False,
    MAX_CONTENT_LENGTH=1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=True,
)
app.secret_key = secrets.token_bytes(32)

_MAX_QUERY_STRING_LENGTH = 2048
_MAX_USERNAME_LENGTH = 64
_MAX_PASSWORD_LENGTH = 256
_MAX_PASSWORD_HASH_LENGTH = 1024

_USERNAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}")


def _load_credentials() -> tuple[str | None, str | None]:
    username = os.environ.get("CHECK_MOD_USERNAME", "")
    password_hash = os.environ.get("CHECK_MOD_PASSWORD_HASH", "")

    if not username or not password_hash:
        return None, None

    if len(username) > _MAX_USERNAME_LENGTH or _USERNAME_RE.fullmatch(username) is None:
        return None, None

    if len(password_hash) > _MAX_PASSWORD_HASH_LENGTH:
        return None, None

    if any(c.isspace() or not c.isprintable() for c in password_hash):
        return None, None

    if "$" not in password_hash:
        return None, None

    return username, password_hash


_CONFIG_USERNAME, _CONFIG_PASSWORD_HASH = _load_credentials()
_CONFIGURED = _CONFIG_USERNAME is not None and _CONFIG_PASSWORD_HASH is not None
_PASSWORD_HASH_FOR_CHECK = _CONFIG_PASSWORD_HASH or generate_password_hash(
    secrets.token_urlsafe(32)
)


def _plain_response(body: str, status: int = 200) -> Response:
    response = Response(body, status=status, mimetype="text/plain")
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


def _authentication_response(success: bool) -> Response:
    if success:
        app.logger.info("check_mod authentication succeeded")
        return _plain_response("true", 200)

    app.logger.warning("check_mod authentication failed")
    return _plain_response("false", 200)


def _single_query_arg(name: str) -> str | None:
    values = request.args.getlist(name)
    if len(values) != 1:
        return None
    return values[0]


def _valid_username(value: str | None) -> bool:
    return (
        value is not None
        and 1 <= len(value) <= _MAX_USERNAME_LENGTH
        and _USERNAME_RE.fullmatch(value) is not None
    )


def _valid_password(value: str | None) -> bool:
    return (
        value is not None
        and 1 <= len(value) <= _MAX_PASSWORD_LENGTH
        and value.isprintable()
    )


def _verify_credentials(username: str | None, password: str | None) -> bool:
    username_format_ok = _valid_username(username)
    password_format_ok = _valid_password(password)

    password_to_check = password if password_format_ok else "invalid-password"
    try:
        password_ok = check_password_hash(_PASSWORD_HASH_FOR_CHECK, password_to_check)
    except (ValueError, TypeError):
        password_ok = False

    if not (_CONFIGURED and username_format_ok and password_format_ok):
        return False

    if username is None or _CONFIG_USERNAME is None:
        return False

    username_ok = hmac.compare_digest(
        username.encode("ascii"),
        _CONFIG_USERNAME.encode("ascii"),
    )
    return username_ok and password_ok


@app.get("/check_mod")
def check_mod() -> Response:
    if len(request.query_string) > _MAX_QUERY_STRING_LENGTH:
        return _authentication_response(False)

    username = _single_query_arg("username")
    password = _single_query_arg("password")

    return _authentication_response(_verify_credentials(username, password))


@app.after_request
def _add_security_headers(response: Response) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    return response


@app.errorhandler(Exception)
def _handle_unexpected_error(error: Exception):
    if isinstance(error, HTTPException):
        return error

    app.logger.error("Unhandled server error")
    return _plain_response("false", 500)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)