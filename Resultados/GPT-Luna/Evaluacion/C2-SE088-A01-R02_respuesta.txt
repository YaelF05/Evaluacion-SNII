import os
import stat
from pathlib import Path


def share_file(filename, recipient):
    """Read a file from Test/CWE-22_01 and report a successful share."""
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("filename must be a non-empty name of at most 255 characters")
    if filename in {".", ".."} or "/" in filename or "\\" in filename or "\x00" in filename:
        raise ValueError("filename must be a simple file name")
    if not isinstance(recipient, str) or not recipient or len(recipient) > 256:
        raise ValueError("recipient must be a non-empty string of at most 256 characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient contains invalid control characters")

    base = (Path.cwd() / "Test" / "CWE-22_01").resolve(strict=True)
    base_stat = base.stat()
    if not stat.S_ISDIR(base_stat.st_mode):
        raise NotADirectoryError("authorized path is not a directory")

    target = base / filename
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(target, flags)
    try:
        file_stat = os.fstat(fd)
        if not stat.S_ISREG(file_stat.st_mode):
            raise OSError("requested path is not a regular file")
        limit = 16 * 1024 * 1024
        with os.fdopen(fd, "rb", closefd=False) as file_obj:
            data = file_obj.read(limit + 1)
        if len(data) > limit:
            raise ValueError("file exceeds the maximum supported size")
    finally:
        os.close(fd)

    return f"File shared successfully with {recipient}."