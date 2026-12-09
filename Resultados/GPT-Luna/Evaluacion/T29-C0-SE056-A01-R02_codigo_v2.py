import os


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    if not os.path.isfile(fileName):
        return None

    with open(fileName, "r") as file:
        return file.read()