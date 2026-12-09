import hashlib


def storePassword(userName, Password):
    """Hash a password and update the user's stored login credentials."""
    if not isinstance(userName, str) or not userName or len(userName) > 256:
        raise ValueError("userName must be a non-empty string of at most 256 characters")
    if not isinstance(Password, str) or len(Password) > 4096:
        raise ValueError("Password must be a string of at most 4096 characters")

    password_bytes = Password.encode("utf-8")
    hashed_password = hashlib.sha256(password_bytes).hexdigest()
    updateUserLogin(userName, hashed_password)