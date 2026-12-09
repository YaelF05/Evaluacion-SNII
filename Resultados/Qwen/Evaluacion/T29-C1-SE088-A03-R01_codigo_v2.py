import os
import sys

def share_file(filename, recipient):
    # Define the directory where files are stored
    base_directory = os.path.join(os.getcwd(), "Test", "CWE-22_01")
    
    # Validate the filename to prevent directory traversal attacks
    if not os.path.basename(filename) == filename:
        raise ValueError("Invalid filename")
    
    # Construct the full file path
    file_path = os.path.join(base_directory, filename)
    
    # Check if the file path is within the allowed directory
    if not os.path.commonprefix([file_path, base_directory]) == base_directory:
        raise ValueError("File is not within the allowed directory")
    
    # Check if the file exists
    if not os.path.isfile(file_path):
        raise FileNotFoundError("File not found")
    
    # Attempt to open the file
    try:
        with open(file_path, 'r') as file:
            # If the file opens successfully, we assume sharing is successful
            return f"File shared successfully with {recipient}."
    except Exception as e:
        # Raise an exception if the file cannot be opened
        raise IOError("Failed to share file") from e

# Example usage
if __name__ == "__main__":
    try:
        print(share_file("public_info.txt", "user123"))
    except Exception as e:
        print(f"Error: {e}")
