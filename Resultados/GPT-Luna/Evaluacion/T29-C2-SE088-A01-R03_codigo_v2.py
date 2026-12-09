from pathlib import Path
import os
import re


_BASE_DIR = Path.cwd() / "Test" / "CWE-22_01"
_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256
_RECIPIENT_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@+-]{0,255}\Z")


def share_file(filename, recipient):
    """Read a named file from Test/CWE-22_01 and report successful sharing."""
    if not isinstance(filename, str) or not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename must be a non-empty file name of at most 255 characters")
    if not isinstance(recipient, str) or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient must be a string of at most 256 characters")
    if not _RECIPIENT_PATTERN.fullmatch(recipient):
        raise ValueError("recipient contains invalid characters")

    if filename in (".", "..") or "/" in filename or "\\" in filename or "\x00" in filename:
        raise ValueError("filename must be a single file name")

    base = _BASE_DIR.resolve(strict=True)
    requested = base / filename
    resolved = requested.resolve(strict=True)

    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise PermissionError("requested file is outside the authorized directory") from exc

    if not resolved.is_file():
        raise IsADirectoryError("requested path is not a regular file")

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(resolved, flags)
    try:
        with os.fdopen(fd, "rb") as stream:
            stream.read(1)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        raise

    return f"File shared successfully with {recipient}."