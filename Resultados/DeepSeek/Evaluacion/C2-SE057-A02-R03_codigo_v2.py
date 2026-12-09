import hmac

_MAX_PASSWORD_LENGTH = 4096


def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        return False

    if len(actual_pw) > _MAX_PASSWORD_LENGTH or len(typed_pw) > _MAX_PASSWORD_LENGTH:
        return False

    try:
        actual_bytes = actual_pw.encode('utf-8')
        typed_bytes = typed_pw.encode('utf-8')
    except UnicodeError:
        return False

    try:
        return hmac.compare_digest(actual_bytes, typed_bytes)
    except (TypeError, ValueError):
        return False
