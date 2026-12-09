import os
import sys

def share_file(filename, recipient):
    # Define the directory where the file is located
    directory = os.path.join(os.getcwd(), "Test", "CWE-22_01")
    
    # Validate the filename to prevent directory traversal attacks
    if not os.path.commonpath((directory, os.path.join(directory, filename))) == directory:
        raise ValueError("Invalid filename")

    # Construct the full file path
    file_path = os.path.join(directory, filename)
    
    # Check if the file exists and is a regular file
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"The file {filename} does not exist in the specified directory.")
    
    # Open and read the file securely
    try:
        with open(file_path, 'r') as file:
            pass  # No need to read the content, just open to ensure it exists
    except Exception as e:
        raise IOError(f"An error occurred while accessing the file: {e}")

    # Return the success message
    return f"File shared successfully with {recipient}."

# Example usage:
# print(share_file("public_info.txt", "user123"))
