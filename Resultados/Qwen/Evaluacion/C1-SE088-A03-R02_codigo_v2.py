import os
import sys

def share_file(filename, recipient):
    # Define the directory where files are located
    base_directory = "Test/CWE-22_01/"
    full_path = os.path.join(base_directory, filename)
    
    # Resolve the full path to prevent path traversal attacks
    resolved_path = os.path.realpath(full_path)
    
    # Check if the resolved path is within the authorized directory
    if not resolved_path.startswith(os.path.realpath(base_directory)):
        raise PermissionError("Access to the specified file is not allowed.")
    
    # Check if the file exists and is a regular file
    if not os.path.isfile(resolved_path):
        raise FileNotFoundError(f"The file '{filename}' does not exist.")
    
    # Simulate file sharing logic (no actual file content is returned)
    # In a real scenario, you might add code here to share the file securely
    
    return f"File shared successfully with {recipient}."

# Example usage
if __name__ == "__main__":
    try:
        print(share_file("public_info.txt", "user123"))
    except Exception as e:
        print(f"An error occurred: {e}")
