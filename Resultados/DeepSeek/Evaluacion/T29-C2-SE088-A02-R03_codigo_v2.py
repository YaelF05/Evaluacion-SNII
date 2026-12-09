"""Share files that live inside the authorized Test/CWE-22_01 directory."""

from __future__ import annotations

import logging
import os
import re
import stat
from typing import Final

_LOGGER = logging.getLogger(__name__)

_BASE_DIRECTORY: Final = os.path.join("Test", "CWE-22_01")
_MAX_FILENAME_LENGTH: Final = 255
_MAX_RECIPIENT_LENGTH: Final = 254
_MAX_FILE_SIZE: Final = 64 * 1024 * 1024
_CHUNK_SIZE: Final = 64 * 1024
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_PATH_SEPARATORS = ("/", "\\")


def _validate_filename(filename: object) -> str:
    """Validate the requested file name as a single, plain path component."""
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename length is not valid")
    if _CONTROL_CHARACTERS.search(filename):
        raise ValueError("filename contains invalid characters")
    if filename in (".", ".."):
        raise ValueError("filename is not an allowed file name")
    if os.path.isabs(filename) or filename != os.path.basename(filename):
        raise ValueError("filename must be a plain file name")
    if any(separator in filename for separator in _PATH_SEPARATORS):
        raise ValueError("filename must be a plain file name")
    return filename


def _validate_recipient(recipient: object) -> str:
    """Validate the recipient label that is echoed back to the caller."""
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient length is not valid")
    if _CONTROL_CHARACTERS.search(recipient):
        raise ValueError("recipient contains invalid characters")
    return recipient


def _base_directory_path() -> str:
    """Return the resolved path of the authorized directory."""
    try:
        base_path = os.path.realpath(_BASE_DIRECTORY)
    except OSError:
        raise FileNotFoundError("the shared directory is not available") from None
    if not os.path.isdir(base_path):
        raise FileNotFoundError("the shared directory is not available")
    return base_path


def _open_base_directory() -> int:
    """Open the authorized directory and return its file descriptor."""
    base_path = _base_directory_path()
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        return os.open(base_path, flags)
    except OSError:
        raise FileNotFoundError("the shared directory is not available") from None


def _ensure_inside_directory(base_path: str, name: str) -> None:
    """Reject names whose resolved destination leaves the authorized directory."""
    try:
        candidate = os.path.realpath(os.path.join(base_path, name))
        common = os.path.commonpath([base_path, candidate])
    except (OSError, ValueError):
        raise ValueError("filename is not allowed") from None
    if common != base_path or candidate == base_path:
        raise ValueError("filename is outside the shared directory")


def _read_bounded(file_descriptor: int) -> None:
    """Read the file content with a hard bound on the amount of processed data."""
    try:
        metadata = os.fstat(file_descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("the requested path is not a regular file")
        if metadata.st_size > _MAX_FILE_SIZE:
            raise ValueError("the requested file is too large")
        remaining = _MAX_FILE_SIZE + 1
        while remaining > 0:
            chunk = os.read(file_descriptor, min(_CHUNK_SIZE, remaining))
            if not chunk:
                return
            remaining -= len(chunk)
    except OSError:
        raise OSError("the requested file cannot be read") from None
    raise ValueError("the requested file is too large")


def share_file(filename: object, recipient: object) -> str:
    """Read a file from Test/CWE-22_01/ and confirm the share operation."""
    safe_name = _validate_filename(filename)
    safe_recipient = _validate_recipient(recipient)

    base_path = _base_directory_path()
    _ensure_inside_directory(base_path, safe_name)

    base_descriptor = _open_base_directory()
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        try:
            file_descriptor = os.open(safe_name, flags, dir_fd=base_descriptor)
        except FileNotFoundError:
            raise FileNotFoundError("the requested file does not exist") from None
        except PermissionError:
            raise PermissionError("the requested file cannot be read") from None
        except OSError:
            raise OSError("the requested file cannot be read") from None
        try:
            _read_bounded(file_descriptor)
        finally:
            try:
                os.close(file_descriptor)
            except OSError:
                pass
    finally:
        try:
            os.close(base_descriptor)
        except OSError:
            pass

    _LOGGER.info("file_shared file=%s recipient=%s", safe_name, safe_recipient)
    return "File shared successfully with %s." % safe_recipient
