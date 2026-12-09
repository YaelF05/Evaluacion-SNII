def validate_password(actual_pw, typed_pw):
    """Return whether the two passwords match character by character."""
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        return False
    return len(actual_pw) == len(typed_pw) and all(
        actual_char == typed_char
        for actual_char, typed_char in zip(actual_pw, typed_pw)
    )