import os
import sys

def share_file(filename, recipient):
    # Define the authorized directory
    authorized_directory = os.path.join(os.getcwd(), "Test/CWE-22_01/")
    
    # Validate and sanitize the filename to prevent directory traversal attacks
    if not os.path.basename(filename) == filename:
        raise ValueError("Invalid filename")
    
    # Construct the full file path
    file_path = os.path.join(authorized_directory, filename)
    
    # Resolve the file path to ensure it stays within the authorized directory
    resolved_path = os.path.realpath(file_path)
    
    # Check if the resolved path is within the authorized directory
    if not resolved_path.startswith(authorized_directory):
        raise PermissionError("File access is not allowed")
    
    # Attempt to open the file
    try:
        with open(resolved_path, 'rb'):
            pass  # Just open and close the file, no need to read content
    except FileNotFoundError:
        raise FileNotFoundError("The requested file does not exist")
    except PermissionError:
        raise PermissionError("Permission denied to access the file")
    except Exception as e:
        raise Exception(f"An error occurred while accessing the file: {str(e)}")
    
    # If the file was successfully accessed, return the success message
    return f"File shared successfully with {recipient}."

# Example usage
# print(share_file("public_info.txt", "user123"))
