import os

def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    # Validate the format and type of the file name
    if not isinstance(fileName, str):
        raise ValueError("File name must be a string")

    # Validate the length of the file name
    if len(fileName) > 1024:
        raise ValueError("File name is too long")

    # Resolve the file path and verify it stays inside the authorized directory
    authorized_directory = "/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-ov1v9qan"
    file_path = os.path.abspath(os.path.join(authorized_directory, fileName))
    if not file_path.startswith(authorized_directory):
        raise ValueError("File path is outside the authorized directory")

    # Check if the file exists
    if not os.path.isfile(file_path):
        raise FileNotFoundError("File does not exist")

    # Read the file and return its content
    with open(file_path, 'r') as file:
        content = file.read()
    return content
