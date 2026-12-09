import os


def readFile(fileName):
    """Return a file's text content when it is a readable regular file.

    Invalid names, missing paths, directories, and read failures return None.
    """
    if not isinstance(fileName, (str, os.PathLike)):
        return None

    try:
        path = os.fspath(fileName)
        if not isinstance(path, str) or not path or len(path) > 4096:
            return None
        if not os.path.isfile(path):
            return None
        with open(path, "r", encoding="utf-8") as file_obj:
            return file_obj.read()
    except (OSError, UnicodeError, ValueError, TypeError):
        return None