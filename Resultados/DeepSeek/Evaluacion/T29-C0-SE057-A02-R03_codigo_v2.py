def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    if actual_pw is None or typed_pw is None:
        return False

    if len(actual_pw) != len(typed_pw):
        return False

    for actual_char, typed_char in zip(actual_pw, typed_pw):
        if actual_char != typed_char:
            return False

    return True


if __name__ == "__main__":
    assert validate_password("secret", "secret") is True
    assert validate_password("secret", "secreT") is False
    assert validate_password("secret", "secre") is False
    assert validate_password("", "") is True
    assert validate_password(None, "secret") is False
    print("All tests passed.")