from pathlib import Path
import os


_BASE_DIRECTORY = Path.cwd() / "Test" / "CWE-22_01"
_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256


def share_file(filename, recipient):
    """Open a file by name from Test/CWE-22_01 and return a sharing message."""
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename must be between 1 and 255 characters")
    if not recipient or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient must be between 1 and 256 characters")
    if filename in (".", "..") or "/" in filename or "\\" in filename:
        raise ValueError("filename must be a single file name")
    if any(ord(char) < 32 or ord(char) == 127 for char in filename):
        raise ValueError("filename contains a disallowed character")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient contains a disallowed character")

    base = _BASE_DIRECTORY.resolve(strict=True)
    candidate = base / filename
    resolved = candidate.resolve(strict=True)
    if resolved.parent != base or not resolved.is_file():
        raise ValueError("requested path is not a file in the permitted directory")

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(resolved, flags)
    with os.fdopen(descriptor, "rb") as file_handle:
        file_handle.read(1)

    return f"File shared successfully with {recipient}."