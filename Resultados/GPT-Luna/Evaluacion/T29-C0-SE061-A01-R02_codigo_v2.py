import hashlib


def storePassword(userName, Password):
    """Hash the password and update the database with the username and hashed password."""
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    updateUserLogin(userName, hashed_password)