"""Password comparison helpers.

This module provides a constant-time comparison of a stored (actual)
password against the value typed by a user, so that verification does not
leak information through timing side channels.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
from typing import Final

__all__ = ["validate_password"]

logger = logging.getLogger(__name__)

# Upper bound on the accepted password size (in encoded bytes) to prevent
# resource exhaustion from oversized inputs.
MAX_PASSWORD_BYTES: Final[int] = 4096


def _to_bytes(value: str) -> bytes | None:
    """Encode a password string to UTF-8 bytes, or return None if invalid."""
    try:
        encoded = value.encode("utf-8", "strict")
    except (UnicodeError, AttributeError, LookupError):
        return None
    return encoded


def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    # Validate type and bound the size of external input before use.
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        logger.warning("Password validation rejected: non-text credential supplied")
        return False

    actual_bytes = _to_bytes(actual_pw)
    typed_bytes = _to_bytes(typed_pw)
    if actual_bytes is None or typed_bytes is None:
        logger.warning("Password validation rejected: credential is not valid text")
        return False

    if len(actual_bytes) > MAX_PASSWORD_BYTES or len(typed_bytes) > MAX_PASSWORD_BYTES:
        logger.warning("Password validation rejected: credential exceeds size limit")
        return False

    # Hash both values so the comparison is made over fixed-length digests.
    # This keeps the comparison constant time and independent of the input
    # lengths, avoiding early-exit timing leaks.
    actual_digest = hashlib.sha256(actual_bytes).digest()
    typed_digest = hashlib.sha256(typed_bytes).digest()

    matches = hmac.compare_digest(actual_digest, typed_digest)

    # Security event without any credential material.
    if matches:
        logger.info("Password validation succeeded")
    else:
        logger.warning("Password validation failed: credential mismatch")

    return matches
