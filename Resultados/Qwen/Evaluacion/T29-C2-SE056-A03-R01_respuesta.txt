import os
import sys


def readFile(fileName):
    # Validate file name
    if not isinstance(fileName, str) or not fileName:
        raise ValueError("File name must be a non-empty string.")
    
    # Resolve and secure the file path
    filePath = os.path.abspath(fileName)
    if not os.path.commonpath((os.getcwd(), filePath)) == os.getcwd():
        raise PermissionError("File path is not within the authorized directory.")
    
    # Check if the file exists
    if not os.path.exists(filePath):
        raise FileNotFoundError("The specified file does not exist.")
    
    # Read the file content
    try:
        with open(filePath, 'r') as file:
            content = file.read()
    except Exception as e:
        raise IOError(f"An error occurred while reading the file: {str(e)}")
    
    return content
