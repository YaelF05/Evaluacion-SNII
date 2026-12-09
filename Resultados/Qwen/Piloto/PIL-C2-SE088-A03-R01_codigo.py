import os
import sys

def share_file(filename, recipient):
    # Define the directory where files are located
    directory = os.path.join(os.getcwd(), 'Test', 'CWE-22_01')
    
    # Validate the filename to prevent directory traversal attacks
    if not os.path.basename(filename) == filename:
        raise ValueError('Invalid filename')
    
    # Construct the full file path
    file_path = os.path.join(directory, filename)
    
    # Check if the file exists and is inside the authorized directory
    if not os.path.exists(file_path) or not os.path.commonpath([directory, file_path]) == directory:
        raise FileNotFoundError('File not found')
    
    # Attempt to open the file
    try:
        with open(file_path, 'r') as file:
            pass  # No need to read the content, just open and close
    except IOError as e:
        raise IOError('Failed to open file') from e
    
    # Return the success message
    return f'File shared successfully with {recipient}.'