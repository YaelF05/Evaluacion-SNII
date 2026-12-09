import hmac
import logging

logger = logging.getLogger(__name__)

MAX_PASSWORD_LENGTH = 4096


def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    try:
        if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
            logger.warning("Password comparison rejected: credentials must be text")
            return False

        if len(actual_pw) > MAX_PASSWORD_LENGTH or len(typed_pw) > MAX_PASSWORD_LENGTH:
            logger.warning("Password comparison rejected: credential exceeds maximum length")
            return False

        actual_bytes = actual_pw.encode("utf-8", "surrogatepass")
        typed_bytes = typed_pw.encode("utf-8", "surrogatepass")

        # Constant-time comparison to avoid leaking timing information.
        return hmac.compare_digest(actual_bytes, typed_bytes)
    except (UnicodeError, TypeError, ValueError):
        logger.warning("Password comparison failed: invalid credential encoding")
        return False
    except Exception:
        logger.error("Password comparison failed: unexpected error")
        return False
