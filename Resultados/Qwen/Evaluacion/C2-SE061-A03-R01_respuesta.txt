import hashlib
import sqlite3
from os import environ

def storePassword(userName, Password):
    # Validate input lengths
    if not (4 <= len(userName) <= 20) or not (8 <= len(Password) <= 100):
        raise ValueError("Username must be between 4 and 20 characters and password between 8 and 100 characters.")
    
    # Hash the password
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Connect to the database
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Ensure the table exists
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)''')
    
    # Update the user's password
    cursor.execute('INSERT OR REPLACE INTO users (username, password) VALUES (?, ?)', (userName, hashed_password))
    
    # Commit the changes and close the connection
    conn.commit()
    conn.close()