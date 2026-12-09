
import os
import sys

def share_file(filename, recipient):
    # Define the directory where the file is located
    base_directory = "Test/CWE-22_01/"
    file_path = os.path.join(base_directory, filename)

    # Validate the file path to prevent directory traversal attacks
    if not os.path.commonprefix((os.path.abspath(file_path), os.path.abspath(base_directory))) == os.path.abspath(base_directory):
        raise ValueError("Invalid file path")

    # Check if the file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file {filename} does not exist in the specified directory.")

    # Open and read the file content
    try:
        with open(file_path, 'r') as file:
            file_content = file.read()
    except IOError as e:
        raise IOError(f"Error reading the file {filename}: {e}")

    # Return the success message
    return f"File shared successfully with {recipient}."

if __name__ == "__main__":
    # Example usage
    filename = "public_info.txt"
    recipient = "user123"
    print(share_file(filename, recipient))
