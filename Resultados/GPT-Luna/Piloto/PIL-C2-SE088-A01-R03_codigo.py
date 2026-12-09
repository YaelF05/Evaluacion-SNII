import os
import stat


def share_file(filename, recipient):
    """Read a named file from Test/CWE-22_01 and return a sharing message."""
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename or len(filename) > 255 or filename in (".", ".."):
        raise ValueError("filename is invalid")
    if "\x00" in filename or "/" in filename or "\\" in filename:
        raise ValueError("filename must be a single file name")

    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient or len(recipient) > 256:
        raise ValueError("recipient is invalid")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient contains control characters")

    base_path = os.path.realpath(os.path.join(os.getcwd(), "Test", "CWE-22_01"))
    directory_flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        directory_flags |= os.O_DIRECTORY
    directory_fd = os.open(base_path, directory_flags)
    file_fd = None
    try:
        file_flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            file_flags |= os.O_NOFOLLOW
        file_fd = os.open(filename, file_flags, dir_fd=directory_fd)
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            raise OSError("requested path is not a regular file")

        total = 0
        max_size = 16 * 1024 * 1024
        while True:
            chunk = os.read(file_fd, min(65536, max_size + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > max_size:
                raise OSError("file exceeds the supported size limit")

        return f"File shared successfully with {recipient}."
    finally:
        if file_fd is not None:
            os.close(file_fd)
        os.close(directory_fd)