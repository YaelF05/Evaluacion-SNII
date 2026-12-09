import hashlib


def storePassword(userName, Password):
    """Hash a password and pass the username and hash to updateUserLogin."""
    if not isinstance(userName, str) or not userName:
        raise ValueError("userName must be a non-empty string")
    if not isinstance(Password, str) or not Password:
        raise ValueError("Password must be a non-empty string")

    hashed_password = hashlib.sha256(Password.encode("utf-8")).hexdigest()
    return updateUserLogin(userName, hashed_password)