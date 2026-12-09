def validate_password(actual_pw, typed_pw):
    """Compare two password strings and return whether they match exactly."""
    if type(actual_pw) is not str or type(typed_pw) is not str:
        return False
    return actual_pw == typed_pw