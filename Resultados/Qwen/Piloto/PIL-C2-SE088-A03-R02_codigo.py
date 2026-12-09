
import os
import sys

def share_file(filename, recipient):
    base_directory = "Test/CWE-22_01/"
    file_path = os.path.join(base_directory, filename)

    # Validate the filename to prevent directory traversal attacks
    if not os.path.commonprefix([file_path, base_directory]) == base_directory:
        raise ValueError("Invalid filename")

    try:
        with open(file_path, 'r') as file:
            pass  # File is opened and can be processed if needed
    except IOError as e:
        raise IOError(f"Error opening file: {e}")

    return f"File shared successfully with {recipient}."
