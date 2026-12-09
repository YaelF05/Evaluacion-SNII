import os
import stat
from pathlib import Path


def share_file(filename, recipient):
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("filename must be a non-empty file name of at most 255 characters")
    if filename in {".", ".."} or "/" in filename or "\\" in filename or "\0" in filename:
        raise ValueError("filename must name a file directly inside the sharing directory")

    if not isinstance(recipient, str) or not recipient or len(recipient) > 256:
        raise ValueError("recipient must be a non-empty string of at most 256 characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient must not contain control characters")

    cwd = Path.cwd().resolve(strict=True)
    directory = (cwd / "Test" / "CWE-22_01").resolve(strict=True)
    if not directory.is_dir():
        raise NotADirectoryError("sharing directory is not a directory")
    try:
        directory.relative_to(cwd)
    except ValueError as exc:
        raise ValueError("sharing directory must remain inside the current working directory") from exc

    dir_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    file_fd = None
    try:
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(filename, flags, dir_fd=dir_fd)
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            raise ValueError("requested path is not a regular file")

        total = 0
        while True:
            chunk = os.read(file_fd, min(65536, 16 * 1024 * 1024 + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > 16 * 1024 * 1024:
                raise ValueError("file exceeds the 16 MiB size limit")
    finally:
        if file_fd is not None:
            os.close(file_fd)
        os.close(dir_fd)

    return f"File shared successfully with {recipient}."