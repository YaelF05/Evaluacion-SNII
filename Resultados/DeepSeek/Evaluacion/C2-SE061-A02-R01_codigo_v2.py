import base64
import hashlib
import logging
import os

logger = logging.getLogger(__name__)

MAX_USERNAME_LENGTH = 150
MAX_PASSWORD_LENGTH = 1024

_SALT_BYTES = 16
_KEY_BYTES = 32
_SCRYPT_N = 2 ** 14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024
_SCHEME = "scrypt"


def _validate_username(user_name):
    if not isinstance(user_name, str):
        raise TypeError("userName must be a string")
    if not user_name or len(user_name) > MAX_USERNAME_LENGTH:
        raise ValueError("userName length is out of the allowed range")
    for char in user_name:
        if ord(char) < 0x20 or ord(char) == 0x7F:
            raise ValueError("userName contains control characters")


def _validate_password(password):
    if not isinstance(password, str):
        raise TypeError("Password must be a string")
    if not password:
        raise ValueError("Password must not be empty")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("Password length is out of the allowed range")


def _hash_password(password):
    """Derive a salted, memory-hard hash using a dedicated password KDF."""
    salt = os.urandom(_SALT_BYTES)
    derived_key = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        maxmem=_SCRYPT_MAXMEM,
        dklen=_KEY_BYTES,
    )
    return "$".join(
        (
            _SCHEME,
            str(_SCRYPT_N),
            str(_SCRYPT_R),
            str(_SCRYPT_P),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(derived_key).decode("ascii"),
        )
    )


def updateUserLogin(userName, passwordHash):
    '''
    Persist the username and the already-hashed value.

    The application must supply the real implementation (a parameterized
    query that binds userName and passwordHash as separate parameters).
    '''
    raise NotImplementedError("updateUserLogin is not configured")


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    try:
        _validate_username(userName)
        _validate_password(Password)
        password_hash = _hash_password(Password)
    except (TypeError, ValueError) as exc:
        logger.warning("Rejected update request: invalid input (%s)", type(exc).__name__)
        return False

    try:
        updateUserLogin(userName, password_hash)
    except (OSError, RuntimeError, ValueError, LookupError) as exc:
        logger.error("Update failed (%s)", type(exc).__name__)
        return False

    logger.info("Update completed")
    return True