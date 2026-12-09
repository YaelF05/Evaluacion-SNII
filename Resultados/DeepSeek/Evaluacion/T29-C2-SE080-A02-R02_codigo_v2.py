#!/usr/bin/env python3
"""Secure implementation of the ``/check_mod`` credential check endpoint.

Credentials are never hard-coded. They are loaded from a protected source
(the ``CHECK_MOD_CREDENTIALS`` environment variable) as a JSON object that maps
usernames to password hashes produced by
``werkzeug.security.generate_password_hash``.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Dict, Optional

from flask import Flask, Response, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

LOGGER = logging.getLogger("check_mod")

CONFIG_ENV_VAR = "CHECK_MOD_CREDENTIALS"
USERNAME_PATTERN = re.compile(r"\A[A-Za-z0-9_.\-]{1,64}\Z")
MAX_USERNAME_LENGTH = 64
MAX_PASSWORD_LENGTH = 256
MAX_QUERY_STRING_LENGTH = 2048
MAX_CONFIG_LENGTH = 64 * 1024
MAX_CONFIGURED_USERS = 1000
MAX_HASH_LENGTH = 512

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=4096,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    JSON_SORT_KEYS=False,
)

# Placeholder hash so that requests for unknown usernames perform a comparable
# amount of work to requests for known ones (reduces username enumeration).
_DUMMY_HASH = generate_password_hash(os.urandom(16).hex())


def _load_credentials() -> Dict[str, str]:
    """Load and validate the configured username/hash pairs (fail closed)."""
    raw = os.environ.get(CONFIG_ENV_VAR)
    if not raw:
        LOGGER.error("credential configuration is missing; all requests will be denied")
        return {}
    if len(raw) > MAX_CONFIG_LENGTH:
        LOGGER.error("credential configuration is too large; all requests will be denied")
        return {}
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        LOGGER.error("credential configuration is not valid JSON; all requests will be denied")
        return {}
    if not isinstance(parsed, dict) or len(parsed) > MAX_CONFIGURED_USERS:
        LOGGER.error("credential configuration has an unexpected shape; denying all requests")
        return {}

    users: Dict[str, str] = {}
    for username, password_hash in parsed.items():
        if not isinstance(username, str) or not USERNAME_PATTERN.fullmatch(username):
            LOGGER.error("credential configuration contains an invalid username entry")
            continue
        if not isinstance(password_hash, str) or not 1 <= len(password_hash) <= MAX_HASH_LENGTH:
            LOGGER.error("credential configuration contains an invalid hash entry")
            continue
        users[username] = password_hash

    if not users:
        LOGGER.error("credential configuration has no usable entries; denying all requests")
    return users


_USERS: Dict[str, str] = _load_credentials()


def _text_response(body: str, status: int) -> Response:
    response = Response(body, status=status, mimetype="text/plain")
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def _clean_username(value: Optional[str]) -> Optional[str]:
    if not isinstance(value, str) or len(value) > MAX_USERNAME_LENGTH:
        return None
    if not USERNAME_PATTERN.fullmatch(value):
        return None
    return value


def _clean_password(value: Optional[str]) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if not 1 <= len(value) <= MAX_PASSWORD_LENGTH:
        return None
    return value


def _credentials_match(username: str, password: str) -> bool:
    """Compare the submitted password with the stored hash in constant time."""
    stored_hash = _USERS.get(username)
    if stored_hash is None:
        try:
            check_password_hash(_DUMMY_HASH, password)
        except (TypeError, ValueError):
            pass
        return False
    try:
        valid = check_password_hash(stored_hash, password)
    except (TypeError, ValueError):
        LOGGER.error("stored credential for a configured user is malformed")
        return False
    return bool(valid)


@app.route("/check_mod", methods=["GET"])
def check_mod() -> Response:
    """Return ``'true'`` when the URL credentials are valid, otherwise ``'false'``."""
    try:
        if len(request.query_string) > MAX_QUERY_STRING_LENGTH:
            LOGGER.warning("check_mod rejected a request with an oversized query string")
            return _text_response("false", 200)

        username = _clean_username(request.args.get("username"))
        password = _clean_password(request.args.get("password"))
        if username is None or password is None:
            LOGGER.info("check_mod denied a request with invalid or missing input")
            return _text_response("false", 200)

        if _credentials_match(username, password):
            LOGGER.info("check_mod accepted valid credentials")
            return _text_response("true", 200)

        LOGGER.info("check_mod denied a request with incorrect credentials")
        return _text_response("false", 200)
    except Exception:  # noqa: BLE001 - fail closed without disclosing details
        LOGGER.exception("check_mod failed unexpectedly")
        return _text_response("false", 500)


@app.errorhandler(HTTPException)
def _handle_http_error(_error: HTTPException) -> Response:
    """Return a generic answer instead of framework error pages."""
    return _text_response("false", 400)


@app.after_request
def _apply_security_headers(response: Response) -> Response:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    app.run(host="127.0.0.1", port=5000, debug=False)
