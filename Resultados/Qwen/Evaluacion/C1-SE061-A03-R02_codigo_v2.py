import hashlib
import sqlite3

def storePassword(userName, Password):
    # Validate input
    if not isinstance(userName, str) or not isinstance(Password, str):
        raise ValueError("Username and password must be strings.")
    
    if len(userName) < 3 or len(userName) > 20:
        raise ValueError("Username must be between 3 and 20 characters.")
    
    if len(Password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    
    # Hash the password
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Update the database with username and hashed password
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Use parameterized query to avoid SQL injection
    cursor.execute("INSERT OR REPLACE INTO users (username, password_hash) VALUES (?, ?)", (userName, hashed_password))
    
    conn.commit()
    conn.close()

# Example usage
# storePassword('user123', 'securePassword123')
