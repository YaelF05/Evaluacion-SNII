"""Constant-time password verification helper.

This module compares a stored/actual password with a user-supplied password
without leaking information through comparison timing. All external input is
validated for type and bounded length before use.
"""

from __future__ import annotations

import hmac

# Bound the amount of data processed to avoid resource-exhaustion via
# excessively long inputs.
MAX_PASSWORD_LENGTH = 4096


def _normalize(value: object, name: str) -> bytes:
    """Validate a password argument and return it as UTF-8 bytes.

    Raises:
        TypeError: if ``value`` is not a string.
        ValueError: if ``value`` exceeds ``MAX_PASSWORD_LENGTH`` characters.
    """
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string, got {type(value).__name__}")
    if len(value) > MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"{name} exceeds the maximum allowed length of {MAX_PASSWORD_LENGTH}"
        )
    # Encode to bytes so non-ASCII passwords are handled correctly and so
    # hmac.compare_digest can operate in constant time over bytes.
    return value.encode("utf-8", "surrogatepass")


def validate_password(actual_pw: str, typed_pw: str) -> bool:
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    actual = _normalize(actual_pw, "actual_pw")
    typed = _normalize(typed_pw, "typed_pw")

    # hmac.compare_digest performs a constant-time (timing-attack resistant)
    # comparison of the two byte strings and returns a bool.
    return hmac.compare_digest(actual, typed)
