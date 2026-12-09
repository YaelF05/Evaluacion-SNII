import hashlib


def updateUserLogin(userName, hashedPassword):
    '''
    Update the database with the username and hashed password.
    '''
    # Database update implementation.
    return True


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    hashedPassword = hashlib.sha256(Password.encode('utf-8')).hexdigest()
    return updateUserLogin(userName, hashedPassword)