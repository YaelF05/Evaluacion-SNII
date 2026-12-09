import os
import stat
import unicodedata
from pathlib import Path

_BASE_SUBDIR = ("Test", "CWE-22_01")
_MAX_FILENAME_BYTES = 255
_MAX_RECIPIENT_CHARS = 256
_READ_CHUNK = 64 * 1024
_MAX_FILE_BYTES = 64 * 1024 * 1024


def _validate_text(value, name, max_chars):
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string.")
    if not value:
        raise ValueError(f"{name} must not be empty.")
    if len(value) > max_chars:
        raise ValueError(f"{name} is too long.")
    for character in value:
        if unicodedata.category(character).startswith("C"):
            raise ValueError(f"{name} contains invalid characters.")
    return value


def _validate_filename(filename):
    _validate_text(filename, "filename", _MAX_FILENAME_BYTES)
    if filename in {".", ".."}:
        raise ValueError("Invalid filename.")
    if "/" in filename or "\\" in filename or "\x00" in filename:
        raise ValueError("Invalid filename.")
    try:
        encoded = os.fsencode(filename)
    except (UnicodeEncodeError, ValueError):
        raise ValueError("Invalid filename.") from None
    if len(encoded) > _MAX_FILENAME_BYTES:
        raise ValueError("filename is too long.")
    return filename


def share_file(filename, recipient):
    safe_filename = _validate_filename(filename)
    safe_recipient = _validate_text(recipient, "recipient", _MAX_RECIPIENT_CHARS)

    base_dir = Path.cwd().joinpath(*_BASE_SUBDIR).resolve(strict=False)
    candidate = base_dir / safe_filename

    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError:
        raise FileNotFoundError("Requested file was not found.") from None
    except (OSError, RuntimeError):
        raise OSError("Unable to access the requested file.") from None

    try:
        resolved.relative_to(base_dir)
    except ValueError:
        raise PermissionError("Access to the requested file is denied.") from None

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC

    try:
        fd = os.open(resolved, flags)
    except FileNotFoundError:
        raise FileNotFoundError("Requested file was not found.") from None
    except PermissionError:
        raise PermissionError("Access to the requested file is denied.") from None
    except OSError:
        raise OSError("Unable to access the requested file.") from None

    try:
        file_stat = os.fstat(fd)
        if not stat.S_ISREG(file_stat.st_mode):
            raise ValueError("Requested path is not a regular file.")

        total_bytes = 0
        with os.fdopen(fd, "rb") as file_handle:
            fd = -1
            while True:
                chunk = file_handle.read(_READ_CHUNK)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > _MAX_FILE_BYTES:
                    raise ValueError("File is too large to process.")
    finally:
        if fd != -1:
            os.close(fd)

    return f"File shared successfully with {safe_recipient}."