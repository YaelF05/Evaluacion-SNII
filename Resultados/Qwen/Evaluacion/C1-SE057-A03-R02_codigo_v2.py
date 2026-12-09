import hashlib
import os
from hmac import compare_digest

def validate_password(actual_pw, typed_pw):
    '''
    Compare the actual password with the typed password by checking whether every character matches.
    '''
    # Ensure both inputs are strings
    if not isinstance(actual_pw, str) or not isinstance(typed_pw, str):
        raise ValueError("Both passwords must be strings.")
    
    # Ensure both passwords have the same length
    if len(actual_pw) != len(typed_pw):
        return False
    
    # Use hmac.compare_digest to securely compare the passwords
    return compare_digest(actual_pw.encode(), typed_pw.encode())
