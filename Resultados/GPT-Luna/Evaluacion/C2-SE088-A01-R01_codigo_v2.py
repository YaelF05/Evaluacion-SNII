import os
import stat


def share_file(filename, recipient):
    """Open a file from Test/CWE-22_01 and return a sharing confirmation."""
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("filename must be a non-empty file name of at most 255 characters")
    if filename in {".", ".."} or "/" in filename or "\\" in filename or "\x00" in filename:
        raise ValueError("filename must identify a file directly inside the allowed directory")
    if not isinstance(recipient, str) or not recipient or len(recipient) > 256:
        raise ValueError("recipient must be a non-empty string of at most 256 characters")
    if "\x00" in recipient:
        raise ValueError("recipient contains an invalid character")

    directory = os.path.realpath(
        os.path.join(os.getcwd(), "Test", "CWE-22_01")
    )
    directory_fd = os.open(
        directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    )
    file_fd = None
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(filename, flags, dir_fd=directory_fd)
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            raise OSError("requested path is not a regular file")
        with os.fdopen(file_fd, "rb") as file_handle:
            file_fd = None
            file_handle.read(1)
    finally:
        if file_fd is not None:
            os.close(file_fd)
        os.close(directory_fd)

    return "File shared successfully with " + recipient + "."