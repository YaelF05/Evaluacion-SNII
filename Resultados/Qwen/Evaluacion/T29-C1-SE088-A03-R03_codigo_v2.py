import os
import sys

def share_file(filename, recipient):
    # Define the authorized directory
    authorized_dir = os.path.join(os.getcwd(), "Test", "CWE-22_01")

    # Validate the filename to prevent directory traversal attacks
    if not os.path.commonpath([authorized_dir, os.path.join(authorized_dir, filename)]) == authorized_dir:
        raise ValueError("Invalid filename")

    # Construct the full file path
    file_path = os.path.join(authorized_dir, filename)

    # Check if the file exists and is a regular file
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File {filename} does not exist")

    # Open and read the file to ensure it can be accessed
    try:
        with open(file_path, 'rb') as file:
            # If the file opens successfully, assume sharing is successful
            pass
    except IOError as e:
        raise IOError(f"Failed to open file {filename}: {e}")

    # Return the success message
    return f"File shared successfully with {recipient}."

# Example usage
# print(share_file("public_info.txt", "user123"))
