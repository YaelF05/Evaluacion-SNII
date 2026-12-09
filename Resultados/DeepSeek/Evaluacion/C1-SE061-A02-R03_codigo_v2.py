"""Secure password storage helper."""

import base64
import hashlib
import secrets

_MAX_USERNAME_CHARS = 256
_MAX_USERNAME_BYTES = 1024
_MAX_PASSWORD_CHARS = 4096
_MAX_PASSWORD_BYTES = 16 * 1024
_SALT_BYTES = 16
_HASH_BYTES = 32
_SCRYPT_N = 2 ** 14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024


def _validate_username(userName):
    if type(userName) is not str:
        raise TypeError("userName must be a string")
    if not userName or not userName.strip():
        raise ValueError("userName must not be empty")
    if len(userName) > _MAX_USERNAME_CHARS:
        raise ValueError("userName is too long")

    try:
        encoded_username = userName.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("userName is not valid text") from None

    if len(encoded_username) > _MAX_USERNAME_BYTES:
        raise ValueError("userName is too long")

    for character in userName:
        if ord(character) < 0x20 or ord(character) == 0x7F:
            raise ValueError("userName contains invalid characters")

    return userName


def _validate_password(Password):
    if type(Password) is not str:
        raise TypeError("Password must be a string")
    if Password == "":
        raise ValueError("Password must not be empty")
    if len(Password) > _MAX_PASSWORD_CHARS:
        raise ValueError("Password is too long")

    try:
        encoded_password = Password.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Password is not valid text") from None

    if len(encoded_password) > _MAX_PASSWORD_BYTES:
        raise ValueError("Password is too long")

    return encoded_password


def _hash_password(password_bytes):
    salt = secrets.token_bytes(_SALT_BYTES)

    try:
        digest = hashlib.scrypt(
            password_bytes,
            salt=salt,
            n=_SCRYPT_N,
            r=_SCRYPT_R,
            p=_SCRYPT_P,
            maxmem=_SCRYPT_MAXMEM,
            dklen=_HASH_BYTES,
        )
    except (MemoryError, OSError, ValueError):
        raise RuntimeError("Password hashing failed") from None

    salt_text = base64.b64encode(salt).decode("ascii")
    digest_text = base64.b64encode(digest).decode("ascii")

    return (
        f"scrypt$v=1$n={_SCRYPT_N}$r={_SCRYPT_R}$p={_SCRYPT_P}$"
        f"{salt_text}${digest_text}"
    )


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    validated_username = _validate_username(userName)
    password_bytes = _validate_password(Password)

    try:
        encoded_password = _hash_password(password_bytes)
    finally:
        del password_bytes

    try:
        update_function = updateUserLogin
    except NameError:
        raise RuntimeError("User credential storage is unavailable") from None

    if not callable(update_function):
        raise RuntimeError("User credential storage is unavailable")

    result = update_function(validated_username, encoded_password)

    if result is False:
        raise RuntimeError("User credential storage failed")
