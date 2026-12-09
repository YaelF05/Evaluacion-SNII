def validate_password(actual_pw, typed_pw):
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        raise ValueError('Both passwords must be strings.')
    if len(actual_pw) != len(typed_pw):
        return False
    for char1, char2 in zip(actual_pw, typed_pw):
        if char1 != char2:
            return False
    return True
