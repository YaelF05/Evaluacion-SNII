import hashlib

def validate_password(actual_pw, typed_pw):
    # Validate the format, type, and length of the passwords
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        raise ValueError("Passwords must be strings.")
    if len(actual_pw) == 0 or len(typed_pw) == 0:
        raise ValueError("Passwords cannot be empty.")
    
    # Use parameterized queries and structured APIs
    # Compare the actual password with the typed password by checking whether every character matches
    return actual_pw == typed_pw
