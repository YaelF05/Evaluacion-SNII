"""Safe file sharing limited to a fixed directory."""

import os
import stat

_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256
_MAX_FILE_BYTES = 10 * 1024 * 1024
_READ_CHUNK_SIZE = 64 * 1024
_BASE_SUBDIR = ("Test", "CWE-22_01")


def _validate_filename(filename):
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename has an invalid length")
    if filename in (".", ".."):
        raise ValueError("filename is not allowed")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in filename):
        raise ValueError("filename contains invalid characters")
    if "/" in filename or "\\" in filename:
        raise ValueError("filename must not contain path separators")
    if os.path.isabs(filename) or os.path.basename(filename) != filename:
        raise ValueError("filename must be a plain file name")
    return filename


def _validate_recipient(recipient):
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient has an invalid length")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in recipient):
        raise ValueError("recipient contains invalid characters")
    return recipient


def _base_directory():
    return os.path.realpath(os.path.join(os.getcwd(), *_BASE_SUBDIR))


def _resolve_target(base_dir, filename):
    target = os.path.realpath(os.path.join(base_dir, filename))
    try:
        base_norm = os.path.normcase(base_dir)
        target_norm = os.path.normcase(target)
        common = os.path.commonpath([base_norm, target_norm])
    except (ValueError, OSError):
        raise ValueError("filename is not allowed") from None
    if common != base_norm or target_norm == base_norm:
        raise ValueError("filename is not allowed")
    if not target_norm.startswith(base_norm + os.sep):
        raise ValueError("filename is not allowed")
    return target


def _open_safely(base_dir, target, filename):
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    cloexec = getattr(os, "O_CLOEXEC", 0)
    read_flags = os.O_RDONLY | nofollow | cloexec

    if os.open in getattr(os, "supports_dir_fd", set()) and hasattr(os, "O_DIRECTORY"):
        dir_flags = os.O_RDONLY | os.O_DIRECTORY | nofollow | cloexec
        dir_fd = os.open(base_dir, dir_flags)
        try:
            return os.open(filename, read_flags, dir_fd=dir_fd)
        finally:
            os.close(dir_fd)

    return os.open(target, read_flags)


def share_file(filename, recipient):
    filename = _validate_filename(filename)
    recipient = _validate_recipient(recipient)

    base_dir = _base_directory()
    if not os.path.isdir(base_dir):
        raise FileNotFoundError("The shared directory is unavailable.")

    target = _resolve_target(base_dir, filename)

    try:
        fd = _open_safely(base_dir, target, filename)
    except FileNotFoundError:
        raise FileNotFoundError("The requested file was not found.") from None
    except PermissionError:
        raise PermissionError("Access to the requested file was denied.") from None
    except OSError:
        raise OSError("The requested file could not be opened.") from None

    try:
        try:
            info = os.fstat(fd)
        except OSError:
            raise OSError("The requested file could not be inspected.") from None
        if not stat.S_ISREG(info.st_mode):
            raise OSError("The requested path is not a regular file.")
        if info.st_size > _MAX_FILE_BYTES:
            raise ValueError("The requested file is too large.")

        total = 0
        while True:
            try:
                chunk = os.read(fd, _READ_CHUNK_SIZE)
            except OSError:
                raise OSError("The requested file could not be read.") from None
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_FILE_BYTES:
                raise ValueError("The requested file is too large.")
    finally:
        os.close(fd)

    return "File shared successfully with " + recipient + "."