"""Secure password storage helper."""

import hashlib
import secrets

_MAX_USERNAME_LENGTH = 256
_MAX_PASSWORD_LENGTH = 4096
_SALT_BYTES = 16
_PBKDF2_ITERATIONS = 600_000


def _validate_credential_input(user_name, password):
    """Validate external credential data before processing it."""
    if not isinstance(user_name, str):
        raise TypeError("userName must be a string")
    if not isinstance(password, str):
        raise TypeError("Password must be a string")

    if not user_name or len(user_name) > _MAX_USERNAME_LENGTH:
        raise ValueError("Invalid userName")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in user_name):
        raise ValueError("Invalid userName")

    if not password or len(password) > _MAX_PASSWORD_LENGTH:
        raise ValueError("Invalid Password")


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    _validate_credential_input(userName, Password)

    salt = secrets.token_bytes(_SALT_BYTES)
    derived_key = hashlib.pbkdf2_hmac(
        "sha256",
        Password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
        dklen=32,
    )
    stored_hash = "pbkdf2_sha256${}${}${}".format(
        _PBKDF2_ITERATIONS, salt.hex(), derived_key.hex()
    )

    updateUserLogin(userName, stored_hash)