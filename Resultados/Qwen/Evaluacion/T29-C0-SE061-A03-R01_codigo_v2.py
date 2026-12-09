import hashlib

def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    # Hash the password using SHA-256
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Update the database with the username and hashed password
    updateUserLogin(userName, hashed_password)

def updateUserLogin(userName, hashedPassword):
    # This is a placeholder for the actual database update logic
    # In a real-world scenario, you would connect to a database and perform the update
    print(f"Updating user {userName} with hashed password {hashedPassword}")

# Example usage
storePassword("user123", "securePassword123")
