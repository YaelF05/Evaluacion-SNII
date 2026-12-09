import os
import stat
from pathlib import Path


def share_file(filename, recipient):
    """Read a file from the authorized directory and return a confirmation."""
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("filename must be a non-empty file name of at most 255 characters")
    if filename in {".", ".."} or "/" in filename or "\\" in filename or "\x00" in filename:
        raise ValueError("filename must identify a file directly inside the authorized directory")
    if not isinstance(recipient, str) or not recipient or len(recipient) > 256:
        raise ValueError("recipient must be a non-empty string of at most 256 characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient must not contain control characters")

    root = Path.cwd().resolve(strict=True)
    authorized_dir = (root / "Test" / "CWE-22_01").resolve(strict=True)
    try:
        authorized_dir.relative_to(root)
    except ValueError as exc:
        raise PermissionError("authorized directory resolves outside the working directory") from exc

    if not authorized_dir.is_dir():
        raise NotADirectoryError("authorized directory is unavailable")

    directory_fd = os.open(
        authorized_dir,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
    )
    try:
        file_fd = os.open(
            filename,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=directory_fd,
        )
        try:
            if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                raise ValueError("requested path is not a regular file")
            with os.fdopen(file_fd, "rb", closefd=False) as file_handle:
                while file_handle.read(65536):
                    pass
        finally:
            os.close(file_fd)
    finally:
        os.close(directory_fd)

    return f"File shared successfully with {recipient}."