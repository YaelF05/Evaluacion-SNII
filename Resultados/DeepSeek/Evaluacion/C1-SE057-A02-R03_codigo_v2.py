"""Password comparison helper.

The comparison is performed in constant time so that the time taken to
answer does not reveal how many leading characters matched.  Inputs are
strictly validated and bounded before use.
"""

import hashlib
import hmac

# Upper bound on accepted password length (characters).  Anything larger is
# rejected rather than processed, which keeps the work bounded.
MAX_PASSWORD_LENGTH = 1024


def _to_bytes(value):
    """Validate a candidate password and return its UTF-8 bytes.

    Returns ``None`` when the value is not an acceptable password input so
    that the caller can fail closed.
    """
    if not isinstance(value, str):
        return None
    if len(value) > MAX_PASSWORD_LENGTH:
        return None
    try:
        return value.encode("utf-8", "strict")
    except UnicodeError:
        return None


def _digest(data):
    """Return a fixed-size digest of ``data``."""
    return hashlib.sha256(data).digest()


def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    actual_bytes = _to_bytes(actual_pw)
    typed_bytes = _to_bytes(typed_pw)

    # Fail closed on invalid input (wrong type, too long, unencodable).
    if actual_bytes is None or typed_bytes is None:
        return False

    # Hashing first yields two fixed-size values, so the constant-time
    # comparison below does not leak length information either.
    return hmac.compare_digest(_digest(actual_bytes), _digest(typed_bytes))
