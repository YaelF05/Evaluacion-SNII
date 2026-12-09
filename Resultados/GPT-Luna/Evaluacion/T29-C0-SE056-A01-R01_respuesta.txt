import os


def readFile(fileName):
    """Check whether the file exists, then return its contents."""
    if not os.path.exists(fileName):
        return None

    with open(fileName, "r") as file:
        return file.read()