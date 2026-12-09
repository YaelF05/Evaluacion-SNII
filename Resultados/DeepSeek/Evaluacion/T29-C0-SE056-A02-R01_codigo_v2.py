import os


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    if os.path.exists(fileName):
        with open(fileName, 'r', encoding='utf-8') as file:
            return file.read()
    return None