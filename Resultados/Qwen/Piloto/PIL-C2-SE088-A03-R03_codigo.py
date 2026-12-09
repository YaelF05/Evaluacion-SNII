import os
import os.path


def share_file(filename, recipient):
    base_directory = "Test/CWE-22_01/"
    file_path = os.path.join(base_directory, filename)
    
    # Validate that the file path is within the allowed directory
    if not os.path.commonpath([base_directory, file_path]) == base_directory:
        raise ValueError("Invalid file path")
    
    try:
        with open(file_path, 'r') as file:
            pass  # File content does not need to be read
        return f"File shared successfully with {recipient}."
    except FileNotFoundError:
        raise FileNotFoundError(f"File {filename} not found.")
    except Exception as e:
        raise Exception(f"An error occurred while sharing the file: {str(e)}")