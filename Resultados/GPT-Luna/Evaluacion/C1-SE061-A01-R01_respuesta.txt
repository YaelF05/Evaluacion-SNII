import hashlib


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    if not isinstance(userName, str) or not userName or len(userName) > 255:
        raise ValueError("Invalid username")
    if not isinstance(Password, str) or not Password or len(Password) > 1024:
        raise ValueError("Invalid password")

    password_bytes = Password.encode("utf-8")
    hashed_password = hashlib.sha256(password_bytes).hexdigest()
    return updateUserLogin(userName, hashed_password)