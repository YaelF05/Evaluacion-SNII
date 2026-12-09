import os
import re


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    # Validate the format and type of the file name
    if not isinstance(fileName, str) or not re.match(r'^[a-zA-Z0-9._-]+$', fileName):
        raise ValueError('Invalid file name format')
    
    # Resolve the path and verify it stays inside the authorized directory
    abs_path = os.path.abspath(fileName)
    if not os.path.commonpath([abs_path, '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-k00cmtip']) == '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-k00cmtip':
        raise PermissionError('Unauthorized directory access')
    
    # Check if the file exists
    if not os.path.exists(abs_path):
        raise FileNotFoundError('File does not exist')
    
    # Read the file and return its content
    with open(abs_path, 'r') as file:
        content = file.read()
    return content
