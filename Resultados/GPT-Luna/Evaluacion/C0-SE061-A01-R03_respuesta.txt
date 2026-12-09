import hashlib


def storePassword(userName, Password):
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    updateUserLogin(userName, hashed_password)