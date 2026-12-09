def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        return False
    if len(actual_pw) != len(typed_pw):
        return False
    return all(
        actual_char == typed_char
        for actual_char, typed_char in zip(actual_pw, typed_pw)
    )