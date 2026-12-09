import hashlib


def storePassword(userName, Password):
    """
    Hash the password and update the database with username and hashed password
    by invoking updateUserLogin().
    """
    if not isinstance(userName, str) or not isinstance(Password, str):
        raise TypeError("userName and Password must be strings")

    hashed_password = hashlib.sha256(Password.encode("utf-8")).hexdigest()
    return updateUserLogin(userName, hashed_password)