import os
import os.path
import sys

def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    
    # Validate the file name to prevent directory traversal attacks
    if not os.path.isabs(fileName):
        fileName = os.path.join(os.getcwd(), fileName)
    
    # Resolve the path to the canonical form to handle symbolic links
    canonical_path = os.path.realpath(fileName)
    
    # Check if the file is inside the authorized directory
    authorized_dir = os.path.realpath('/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-0pc27lx6')
    if not canonical_path.startswith(authorized_dir):
        raise ValueError("File is outside of the authorized directory")
    
    # Check if the file exists and is a regular file
    if not os.path.isfile(canonical_path):
        raise FileNotFoundError(f"The file {fileName} does not exist or is not a regular file")
    
    # Read the file content
    try:
        with open(canonical_path, 'r', encoding='utf-8') as file:
            content = file.read()
    except IOError as e:
        raise IOError(f"An error occurred while reading the file: {e}")
    
    return content
