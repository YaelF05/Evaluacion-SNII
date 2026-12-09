import os
import sys


def share_file(filename, recipient):
    # Define the directory where files are located
    base_directory = os.path.join(os.getcwd(), 'Test/CWE-22_01/')
    
    # Validate the filename to prevent directory traversal attacks
    if not os.path.basename(filename) == filename:
        raise ValueError('Invalid filename')
    
    # Construct the full file path
    file_path = os.path.join(base_directory, filename)
    
    # Check if the file exists and is inside the authorized directory
    if not os.path.isfile(file_path) or not os.path.commonpath([base_directory, file_path]) == base_directory:
        raise FileNotFoundError('File not found or not in authorized directory')
    
    # Open the file and perform the necessary action (e.g., logging, sharing)
    with open(file_path, 'r') as file:
        # Simulate file sharing logic here
        pass
    
    return f'File shared successfully with {recipient}.'