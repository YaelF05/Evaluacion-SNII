import hashlib

def storePassword(userName, Password):
    '''
    Hash the password and update the database with username and hashed password by invoking the updateUserLogin() method
    '''
    # Hash the password
    hashed_password = hashlib.sha256(Password.encode()).hexdigest()
    
    # Update the database with the username and hashed password
    updateUserLogin(userName, hashed_password)

def updateUserLogin(userName, hashedPassword):
    # This function would typically interact with a database
    # For the purpose of this task, we'll just print the result
    print(f"Updating user {userName} with hashed password {hashedPassword}")

# Example usage
storePassword("exampleUser", "securePassword123")
