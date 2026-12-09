import hashlib

def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    # Validate input
    if not isinstance(userName, str) or not userName.isalnum():
        raise ValueError('Invalid username')
    if not isinstance(Password, str) or len(Password) < 8:
        raise ValueError('Invalid password')
    
    # Hash the password
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Update the database
    updateUserLogin(userName, hashed_password)