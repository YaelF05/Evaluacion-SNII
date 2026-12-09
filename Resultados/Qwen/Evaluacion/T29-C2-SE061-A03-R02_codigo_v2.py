import hashlib
import sqlite3
from getpass import getpass


def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    if not isinstance(userName, str) or not isinstance(Password, str):
        raise ValueError('Username and password must be strings.')
    if len(userName) == 0 or len(Password) == 0:
        raise ValueError('Username and password cannot be empty.')
    
    # Hash the password using SHA-256
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Connect to the database
    conn = sqlite3.connect('user_database.db')
    c = conn.cursor()
    
    # Update or insert the user with the hashed password
    c.execute('INSERT OR REPLACE INTO users (username, password_hash) VALUES (?, ?)', (userName, hashed_password))
    
    # Commit the changes and close the connection
    conn.commit()
    conn.close()
    


def updateUserLogin(username, password):
    try:
        storePassword(username, password)
    except Exception as e:
        print(f'Error updating user login: {e}')
