import hashlib
import sqlite3

# Function to hash the password using SHA-256
def hash_password(password):
    # Validate password length
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    
    # Create a new sha256 hash object
    sha_signature = hashlib.sha256(password.encode()).hexdigest()
    return sha_signature

# Function to update user login information in the database
def updateUserLogin(userName, hashedPassword):
    # Validate username length
    if len(userName) < 3 or len(userName) > 20:
        raise ValueError("Username must be between 3 and 20 characters long.")
    
    # Connect to the database
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Create table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT
        )
    ''')
    
    # Insert or update the user's password
    cursor.execute('''
        INSERT OR REPLACE INTO users (username, password) VALUES (?, ?)
    ''', (userName, hashedPassword))
    
    # Commit the changes and close the connection
    conn.commit()
    conn.close()

# Main function to store password securely
def storePassword(userName, password):
    # Hash the password
    hashedPassword = hash_password(password)
    
    # Update the user's login information in the database
    updateUserLogin(userName, hashedPassword)

# Example usage
# storePassword('exampleUser', 'securePassword123')
