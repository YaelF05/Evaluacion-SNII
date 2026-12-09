import os
import re
import stat
from pathlib import Path

_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256
_FILENAME_PATTERN = re.compile(r"\A[A-Za-z0-9_][A-Za-z0-9._ -]{0,254}\Z")


def _validate_filename(filename):
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename has an invalid length")
    if not _FILENAME_PATTERN.fullmatch(filename):
        raise ValueError("filename contains invalid characters")
    if filename in (".", ".."):
        raise ValueError("filename is not allowed")
    return filename


def _validate_recipient(recipient):
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient has an invalid length")
    if any(ord(character) < 32 or ord(character) == 127 for character in recipient):
        raise ValueError("recipient contains invalid characters")
    return recipient


def share_file(filename, recipient):
    filename = _validate_filename(filename)
    recipient = _validate_recipient(recipient)

    base_directory = (Path.cwd() / "Test" / "CWE-22_01").resolve(strict=True)
    if not base_directory.is_dir():
        raise NotADirectoryError("The shared directory is not a directory")

    requested_path = (base_directory / filename).resolve(strict=True)
    try:
        requested_path.relative_to(base_directory)
    except ValueError:
        raise PermissionError("The requested file is outside the shared directory") from None

    if not requested_path.is_file():
        raise IsADirectoryError("The requested path is not a regular file")

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC

    descriptor = os.open(requested_path, flags)
    try:
        file_status = os.fstat(descriptor)
        if not stat.S_ISREG(file_status.st_mode):
            raise IsADirectoryError("The requested path is not a regular file")
    finally:
        os.close(descriptor)

    return f"File shared successfully with {recipient}."