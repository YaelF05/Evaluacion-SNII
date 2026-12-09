import os


def readFile(fileName):
    """Return the contents of an existing file, or None if it cannot be read."""
    if not isinstance(fileName, (str, os.PathLike)):
        return None

    try:
        if not os.path.isfile(fileName):
            return None
        with open(fileName, "r", encoding="utf-8") as file:
            return file.read()
    except (OSError, UnicodeError, ValueError):
        return None