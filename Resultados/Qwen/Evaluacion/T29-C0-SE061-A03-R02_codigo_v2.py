import hashlib

def storePassword(userName, password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    # Hash the password using SHA-256
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    # Update the database with the username and hashed password
    updateUserLogin(userName, hashed_password)

def updateUserLogin(userName, hashed_password):
    # This function is a placeholder for the actual database update logic
    # You need to implement the actual database update here
    print(f"Updating user {userName} with hashed password {hashed_password}")

# Example usage
storePassword("exampleUser", "securePassword123")
