import hashlib
import sqlite3

# Database setup
def setup_database():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Hash password
def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# Update user login
def update_user_login(username, password_hash):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO users (username, password_hash)
        VALUES (?, ?)
    ''', (username, password_hash))
    conn.commit()
    conn.close()

# Store password
def storePassword(userName, password):
    # Validate input
    if not isinstance(userName, str) or not isinstance(password, str):
        raise ValueError("Invalid input type")
    if len(userName) > 50 or len(password) > 100:
        raise ValueError("Input length exceeds maximum allowed")

    # Hash the password
    password_hash = hash_password(password)

    # Update the database
    update_user_login(userName, password_hash)

# Setup the database on first run
setup_database()
