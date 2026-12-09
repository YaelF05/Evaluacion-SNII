import os


def readFile(fileName):
    
    # Validate the format and type of the file name
    if not isinstance(fileName, str):
        raise ValueError('File name must be a string')
    
    # Resolve the path securely
    filePath = os.path.abspath(fileName)
    
    # Verify that the file path is inside the authorized directory
    authorizedDir = '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-u3y86ht6'
    if not filePath.startswith(authorizedDir):
        raise PermissionError('File path is outside the authorized directory')
    
    # Check if the file exists
    if not os.path.exists(filePath):
        raise FileNotFoundError('File does not exist')
    
    # Read the file and return its content
    with open(filePath, 'r') as file:
        content = file.read()
    return content
