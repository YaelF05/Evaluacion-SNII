import os

def share_file(filename, recipient):
    # Define the directory where files are located
    base_directory = "Test/CWE-22_01/"
    file_path = os.path.join(base_directory, filename)

    # Validate the filename to prevent directory traversal attacks
    if not os.path.commonpath([base_directory, file_path]) == base_directory:
        raise ValueError("Invalid filename")

    # Check if the file exists in the specified directory
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File {filename} does not exist in {base_directory}")

    # Open the file securely
    try:
        with open(file_path, 'r') as file:
            # Read the file content (not used, but opened securely)
            file_content = file.read()
    except IOError as e:
        raise IOError(f"Failed to read file {filename}: {e}")

    # Return the success message
    return f"File shared successfully with {recipient}."

# Example usage
# print(share_file("public_info.txt", "user123"))
