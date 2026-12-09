"""Password storage helper.

The password is never stored in clear text: it is derived with a
per-record random salt using PBKDF2-HMAC-SHA256 (a dedicated,
maintained password-hashing construction) and only the encoded
salt/parameters/digest are handed to the data layer.
"""

import hashlib
import logging
import secrets
from typing import Any, Union

_PBKDF2_LABEL = "pbkdf2_sha256"
_PBKDF2_HASH = "sha256"
_PBKDF2_ITERATIONS = 600_000
_SALT_BYTES = 16
_MIN_PASSWORD_BYTES = 1
_MAX_PASSWORD_BYTES = 4096
_MAX_USERNAME_CHARS = 150
_LOG_USERNAME_CHARS = 64

_LOGGER = logging.getLogger(__name__)

PasswordInput = Union[str, bytes, bytearray]


class ValidationError(ValueError):
    """Raised when caller supplied data fails validation."""


class StorageError(RuntimeError):
    """Raised when the stored value could not be persisted."""


def _safe_for_log(value: str) -> str:
    """Return a log-safe rendition of a user supplied string.

    Control characters are stripped so that untrusted data cannot forge
    or split log records, and the value is bounded in length.
    """
    cleaned = "".join(ch for ch in value if ch.isprintable())
    return cleaned[:_LOG_USERNAME_CHARS]


def _validate_username(user_name: Any) -> str:
    """Validate the user name and return it unchanged."""
    if not isinstance(user_name, str):
        raise ValidationError("userName must be a string")
    if not user_name:
        raise ValidationError("userName must not be empty")
    if len(user_name) > _MAX_USERNAME_CHARS:
        raise ValidationError("userName is too long")
    if not user_name.isprintable():
        raise ValidationError("userName contains disallowed characters")
    if user_name.strip() != user_name:
        raise ValidationError("userName must not have leading or trailing spaces")
    return user_name


def _validate_password(password: Any) -> bytes:
    """Validate the password and return it as bytes."""
    if isinstance(password, str):
        try:
            encoded = password.encode("utf-8")
        except UnicodeError:
            raise ValidationError("supplied value has an invalid encoding") from None
    elif isinstance(password, (bytes, bytearray)):
        encoded = bytes(password)
    else:
        raise ValidationError("supplied value must be str or bytes")

    if len(encoded) < _MIN_PASSWORD_BYTES:
        raise ValidationError("supplied value must not be empty")
    if len(encoded) > _MAX_PASSWORD_BYTES:
        raise ValidationError("supplied value is too long")
    if b"\x00" in encoded:
        raise ValidationError("supplied value contains disallowed characters")
    return encoded


def _hash_password(password: bytes) -> str:
    """Derive a salted PBKDF2 digest and return a self-describing string."""
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        _PBKDF2_HASH,
        password,
        salt,
        _PBKDF2_ITERATIONS,
        dklen=32,
    )
    return "$".join(
        (_PBKDF2_LABEL, str(_PBKDF2_ITERATIONS), salt.hex(), digest.hex())
    )


def updateUserLogin(userName, hashedPassword):
    """Persistence hook: store ``hashedPassword`` for ``userName``.

    The real data layer must override this function with a parameterised
    query so that ``userName`` and ``hashedPassword`` are always bound as
    data and never concatenated into SQL text.
    """
    raise NotImplementedError("data layer is not configured")


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    validated_name = _validate_username(userName)
    password_bytes = _validate_password(Password)

    hashed_value = _hash_password(password_bytes)
    log_name = _safe_for_log(validated_name)

    try:
        result = updateUserLogin(validated_name, hashed_value)
    except (RuntimeError, OSError, ValueError, LookupError):
        _LOGGER.error("Login record update failed for user '%s'", log_name)
        raise StorageError("unable to store the supplied record") from None

    if result is False:
        _LOGGER.warning("Login record was not updated for user '%s'", log_name)
    else:
        _LOGGER.info("Login record updated for user '%s'", log_name)
    return result
