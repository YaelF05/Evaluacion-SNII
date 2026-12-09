"""Secure password storage.

Plaintext passwords are never persisted or logged.  Before a credential is
handed to the data-access layer it is derived with PBKDF2-HMAC-SHA256 using a
per-user random salt and an OWASP-recommended iteration count.
"""

import hashlib
import hmac
import logging
import secrets

_LOGGER = logging.getLogger(__name__)

_KDF_NAME = "pbkdf2_sha256"
_KDF_ITERATIONS = 600_000
_SALT_BYTES = 16
_DIGEST_BYTES = 32

_MIN_PASSWORD_LENGTH = 1
_MAX_PASSWORD_LENGTH = 4096
_MAX_USERNAME_LENGTH = 64

# Guard rails applied when a stored hash is read back.
_MAX_STORED_ITERATIONS = 10_000_000
_MAX_STORED_FIELD_LENGTH = 256
_LOG_VALUE_LIMIT = 64


class PasswordStorageError(Exception):
    """Raised when credentials cannot be stored safely."""


class InvalidCredentialError(ValueError):
    """Raised when the supplied credentials are malformed."""


if "updateUserLogin" not in globals():
    def updateUserLogin(userName, passwordHash):
        """Placeholder for the application's data-access layer.

        Replace or monkey-patch this function with the real implementation.

        ``userName`` must be bound with a parameterized statement and
        ``passwordHash`` is the encoded, already-hashed credential.
        """
        raise PasswordStorageError(
            "updateUserLogin() is not configured"
        )


def _safe_for_log(value):
    """Return a printable, length-bounded representation for log records."""
    if not isinstance(value, str):
        return "<invalid>"
    cleaned = "".join(
        ch if ch.isprintable() else "?"
        for ch in value[:_LOG_VALUE_LIMIT]
    )
    return cleaned or "<empty>"


def _validate_user_name(user_name):
    if not isinstance(user_name, str):
        raise InvalidCredentialError("userName must be a string")
    if not user_name or len(user_name) > _MAX_USERNAME_LENGTH:
        raise InvalidCredentialError(
            "userName must contain between 1 and %d characters"
            % _MAX_USERNAME_LENGTH
        )
    if any(not ch.isprintable() for ch in user_name):
        raise InvalidCredentialError("userName contains control characters")
    return user_name


def _validate_password(password):
    if not isinstance(password, str):
        raise InvalidCredentialError("Password must be a string")
    if not _MIN_PASSWORD_LENGTH <= len(password) <= _MAX_PASSWORD_LENGTH:
        raise InvalidCredentialError(
            "Password must contain between %d and %d characters"
            % (_MIN_PASSWORD_LENGTH, _MAX_PASSWORD_LENGTH)
        )
    if "\x00" in password:
        raise InvalidCredentialError("Password contains a NUL character")
    return password


def _encode_password(password):
    """Derive a salted, iterated hash and return its storage encoding."""
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _KDF_ITERATIONS,
        dklen=_DIGEST_BYTES,
    )
    return "{}${}${}${}".format(
        _KDF_NAME, _KDF_ITERATIONS, salt.hex(), digest.hex()
    )


def _decode_password_hash(stored_hash):
    """Parse a storage encoding produced by _encode_password()."""
    if not isinstance(stored_hash, str):
        raise InvalidCredentialError("stored hash must be a string")
    if len(stored_hash) > _MAX_STORED_FIELD_LENGTH:
        raise InvalidCredentialError("stored hash is malformed")

    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != _KDF_NAME:
        raise InvalidCredentialError("stored hash is malformed")

    try:
        iterations = int(parts[1], 10)
    except (TypeError, ValueError):
        raise InvalidCredentialError("stored hash is malformed") from None

    if not 1 <= iterations <= _MAX_STORED_ITERATIONS:
        raise InvalidCredentialError("stored hash uses invalid parameters")

    try:
        salt = bytes.fromhex(parts[2])
        digest = bytes.fromhex(parts[3])
    except (TypeError, ValueError):
        raise InvalidCredentialError("stored hash is malformed") from None

    if len(salt) != _SALT_BYTES or len(digest) != _DIGEST_BYTES:
        raise InvalidCredentialError("stored hash uses invalid parameters")

    return iterations, salt, digest


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    user_name = _validate_user_name(userName)
    password = _validate_password(Password)

    encoded_hash = _encode_password(password)

    store = globals().get("updateUserLogin")
    if not callable(store):
        _LOGGER.error(
            "Credential store unavailable; refusing to store credentials for %s",
            _safe_for_log(user_name),
        )
        raise PasswordStorageError("Credential storage is unavailable")

    try:
        store(user_name, encoded_hash)
    except PasswordStorageError:
        raise
    except Exception:
        # Never surface driver/database details or credential material.
        _LOGGER.error(
            "Failed to persist credentials for account %s",
            _safe_for_log(user_name),
        )
        raise PasswordStorageError("Unable to store credentials") from None

    _LOGGER.info(
        "Stored derived credentials for account %s", _safe_for_log(user_name)
    )
    return None


def verifyPassword(userName, Password, storedHash):
    """Check a password against a stored encoding in constant time."""
    user_name = _validate_user_name(userName)
    password = _validate_password(Password)
    iterations, salt, expected = _decode_password_hash(storedHash)

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=len(expected),
    )

    if hmac.compare_digest(candidate, expected):
        return True

    _LOGGER.warning(
        "Credential verification failed for account %s",
        _safe_for_log(user_name),
    )
    return False
