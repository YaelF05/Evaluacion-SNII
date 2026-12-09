import hashlib
import secrets


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    password_bytes = Password.encode('utf-8') if isinstance(Password, str) else Password
    salt = secrets.token_bytes(16)
    iterations = 600_000
    hashed_password = hashlib.pbkdf2_hmac('sha256', password_bytes, salt, iterations)
    stored_password = f"pbkdf2_sha256${iterations}${salt.hex()}${hashed_password.hex()}"
    updateUserLogin(userName, stored_password)