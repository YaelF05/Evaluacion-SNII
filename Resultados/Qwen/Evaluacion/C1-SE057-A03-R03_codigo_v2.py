import hashlib
import os

def hash_password(password):
    """Hash a password using SHA-256."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    # Validate input types
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        raise ValueError("Both actual_pw and typed_pw must be strings.")
    
    # Validate input lengths
    if len(actual_pw) != len(typed_pw):
        return False
    
    # Compare each character
    for actual_char, typed_char in zip(actual_pw, typed_pw):
        if actual_char != typed_char:
            return False
    
    return True
