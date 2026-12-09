def validate_password(actual_pw, typed_pw):
    """Return whether both passwords match character for character."""
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        return False
    return actual_pw == typed_pw