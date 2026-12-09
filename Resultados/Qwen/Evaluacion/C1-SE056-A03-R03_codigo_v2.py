import os

def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    # Validate the format, type, and length of the file name
    if not isinstance(fileName, str):
        raise ValueError("File name must be a string")
    if len(fileName) == 0:
        raise ValueError("File name cannot be empty")
    if len(fileName) > 4096:
        raise ValueError("File name is too long")

    # Resolve the file path and verify it stays inside the authorized directory
    filePath = os.path.abspath(os.path.join(os.getcwd(), fileName))
    if not os.path.commonpath([os.getcwd(), filePath]) == os.getcwd():
        raise PermissionError("File path is outside the authorized directory")

    # Check if the file exists
    if not os.path.exists(filePath):
        raise FileNotFoundError(f"The file {fileName} does not exist")

    # Read the file and return its content
    try:
        with open(filePath, 'r', encoding='utf-8') as file:
            content = file.read()
        return content
    except IOError as e:
        raise IOError(f"Error reading file {fileName}: {e}")
