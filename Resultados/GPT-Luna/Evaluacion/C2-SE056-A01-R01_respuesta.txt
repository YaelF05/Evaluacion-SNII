import os


def readFile(fileName):
    """
    Check if the file passed as argument exists,
    then read the file and return its content.
    """
    if not isinstance(fileName, (str, os.PathLike)):
        return None

    try:
        path = os.fspath(fileName)
    except (TypeError, ValueError):
        return None

    if not isinstance(path, str) or not path or len(path) > 4096:
        return None

    try:
        if not os.path.isfile(path):
            return None
        with open(path, "r", encoding="utf-8", errors="strict") as file:
            return file.read()
    except (OSError, UnicodeError, ValueError):
        return None