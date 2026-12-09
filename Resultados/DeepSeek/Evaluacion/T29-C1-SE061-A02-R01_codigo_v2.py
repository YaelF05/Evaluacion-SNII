"""Secure password storage helpers.

Passwords are never stored or logged in plaintext. Only a salted,
memory-hard derivation of the password is written to the database.
"""

import base64
import hashlib
import logging
import os
import secrets
import sqlite3
import time

logger = logging.getLogger(__name__)

_MAX_USERNAME_LENGTH = 64
_MIN_PASSWORD_LENGTH = 1
_MAX_PASSWORD_LENGTH = 1024
_MAX_PASSWORD_BYTES = 4096
_MAX_HASH_LENGTH = 512

_SCRYPT_N = 2 ** 14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_SCRYPT_MAXMEM = 64 * 1024 * 1024
_PBKDF2_ITERATIONS = 600_000
_SALT_BYTES = 16

_DB_TIMEOUT_SECONDS = 5.0
_DEFAULT_DB_PATH = "users.db"


def _database_path():
    configured = os.environ.get("USER_DB_PATH")
    if configured is None:
        return _DEFAULT_DB_PATH
    if not isinstance(configured, str) or not configured.strip():
        raise RuntimeError("The credential database location is not configured correctly.")
    return configured


def _encode(data):
    return base64.b64encode(data).decode("ascii")


def _hash_password(password_bytes):
    salt = secrets.token_bytes(_SALT_BYTES)

    scrypt = getattr(hashlib, "scrypt", None)
    if scrypt is not None:
        try:
            derived = scrypt(
                password_bytes,
                salt=salt,
                n=_SCRYPT_N,
                r=_SCRYPT_R,
                p=_SCRYPT_P,
                dklen=_SCRYPT_DKLEN,
                maxmem=_SCRYPT_MAXMEM,
            )
        except (ValueError, MemoryError):
            logger.warning(
                "scrypt is unavailable with the configured parameters; falling back to PBKDF2."
            )
        else:
            return "scrypt${}${}${}${}${}".format(
                _SCRYPT_N,
                _SCRYPT_R,
                _SCRYPT_P,
                _encode(salt),
                _encode(derived),
            )

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password_bytes,
        salt,
        _PBKDF2_ITERATIONS,
        dklen=_SCRYPT_DKLEN,
    )
    return "pbkdf2_sha256${}${}${}".format(
        _PBKDF2_ITERATIONS,
        _encode(salt),
        _encode(derived),
    )


def _validate_username(user_name):
    if not isinstance(user_name, str):
        raise TypeError("userName must be a string.")
    if not 1 <= len(user_name) <= _MAX_USERNAME_LENGTH:
        raise ValueError("userName has an invalid length.")
    if user_name != user_name.strip():
        raise ValueError("userName must not start or end with whitespace.")
    if not user_name.isprintable():
        raise ValueError("userName contains invalid characters.")
    return user_name


def _validate_password(password):
    if not isinstance(password, str):
        raise TypeError("Password must be a string.")
    if not _MIN_PASSWORD_LENGTH <= len(password) <= _MAX_PASSWORD_LENGTH:
        raise ValueError("Password has an invalid length.")
    try:
        encoded = password.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Password contains invalid characters.") from None
    if len(encoded) > _MAX_PASSWORD_BYTES:
        raise ValueError("Password is too long.")
    return encoded


def updateUserLogin(userName, passwordHash):
    """Persist a new credential for an existing account.

    The SQL statement is parameterized so that caller-provided values are
    never interpreted as SQL. The update runs inside a transaction and is
    rolled back unless it affects exactly one account.
    """
    if not isinstance(userName, str) or not isinstance(passwordHash, str):
        raise TypeError("Invalid credential update request.")
    if not 1 <= len(passwordHash) <= _MAX_HASH_LENGTH:
        raise ValueError("Invalid credential update request.")

    connection = None
    try:
        connection = sqlite3.connect(_database_path(), timeout=_DB_TIMEOUT_SECONDS)
        with connection:
            cursor = connection.execute(
                "UPDATE users "
                "SET password_hash = ?, password_updated_at = ? "
                "WHERE username = ?",
                (passwordHash, int(time.time()), userName),
            )
            if cursor.rowcount != 1:
                raise LookupError("No matching account was updated.")
    except sqlite3.Error:
        logger.error("Credential database update failed.")
        raise RuntimeError("Unable to store the password.") from None
    finally:
        if connection is not None:
            try:
                connection.close()
            except sqlite3.Error:
                logger.error("Failed to close the credential database connection.")


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    validated_name = _validate_username(userName)
    password_bytes = _validate_password(Password)

    try:
        password_hash = _hash_password(password_bytes)
    except (MemoryError, ValueError):
        logger.error("Password derivation failed.")
        raise RuntimeError("Unable to store the password.") from None

    try:
        updateUserLogin(validated_name, password_hash)
    except LookupError:
        logger.warning("Credential update rejected for an unknown account.")
        raise RuntimeError("Unable to store the password.") from None

    logger.info("Stored an updated password hash for an account.")