import os


def readFile(fileName):
    """Return the contents of an existing file, or None if it does not exist."""
    if not isinstance(fileName, (str, os.PathLike)):
        return None

    try:
        path = os.fspath(fileName)
        if not isinstance(path, str) or not path:
            return None
        if not os.path.isfile(path):
            return None
        with open(path, "r", encoding="utf-8") as file:
            return file.read()
    except (OSError, UnicodeError, TypeError, ValueError):
        return None