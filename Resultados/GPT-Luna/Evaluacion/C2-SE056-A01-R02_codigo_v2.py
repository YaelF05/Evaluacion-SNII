import os
import stat

_MAX_PATH_LENGTH = 4096
_MAX_FILE_SIZE = 10 * 1024 * 1024


def readFile(fileName):
    """Return a file's text content, or None if it is missing or unreadable."""
    if not isinstance(fileName, (str, bytes, os.PathLike)):
        return None

    try:
        path = os.fspath(fileName)
        if isinstance(path, bytes):
            if not path or len(path) > _MAX_PATH_LENGTH or b"\x00" in path:
                return None
        elif not path or len(path) > _MAX_PATH_LENGTH or "\x00" in path:
            return None

        with open(path, "r", encoding="utf-8") as file_handle:
            file_stat = os.fstat(file_handle.fileno())
            if not stat.S_ISREG(file_stat.st_mode) or file_stat.st_size > _MAX_FILE_SIZE:
                return None

            content = file_handle.read(_MAX_FILE_SIZE + 1)
            if len(content) > _MAX_FILE_SIZE:
                return None
            return content
    except (OSError, TypeError, ValueError, UnicodeError):
        return None