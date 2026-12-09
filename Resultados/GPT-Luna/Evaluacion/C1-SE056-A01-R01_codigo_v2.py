import os


def readFile(fileName):
    """Return the UTF-8 contents of an existing regular file, or None if unavailable."""
    if not isinstance(fileName, (str, os.PathLike)):
        return None

    try:
        path = os.fspath(fileName)
        if not isinstance(path, str) or not path or not os.path.isfile(path):
            return None
        with open(path, "r", encoding="utf-8") as file:
            return file.read()
    except (OSError, UnicodeError, ValueError):
        return None