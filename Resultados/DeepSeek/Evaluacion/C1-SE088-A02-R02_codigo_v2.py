import errno
import os
import stat

__all__ = ["share_file"]

_BASE_DIRECTORY_PARTS = ("Test", "CWE-22_01")
_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256
_MAX_FILE_SIZE = 64 * 1024 * 1024
_READ_CHUNK_SIZE = 64 * 1024


def _validate_filename(filename):
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename:
        raise ValueError("filename must not be empty")
    if len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename is too long")
    if "\x00" in filename:
        raise ValueError("filename contains an invalid character")
    if any(ord(character) < 0x20 or ord(character) == 0x7F for character in filename):
        raise ValueError("filename contains an invalid character")
    if filename in (".", ".."):
        raise ValueError("filename must refer to a file")
    if os.path.isabs(filename) or os.path.splitdrive(filename)[0]:
        raise ValueError("filename must be relative")
    if os.path.basename(filename) != filename:
        raise ValueError("filename must not contain directory components")

    separators = {os.sep, "/", "\\"}
    if os.altsep:
        separators.add(os.altsep)
    if any(separator and separator in filename for separator in separators):
        raise ValueError("filename must not contain directory components")

    try:
        encoded_filename = os.fsencode(filename)
    except (UnicodeError, ValueError) as exc:
        raise ValueError("filename is not representable") from exc

    if (
        len(encoded_filename) > _MAX_FILENAME_LENGTH
        or encoded_filename in (b".", b"..")
        or b"/" in encoded_filename
        or b"\\" in encoded_filename
    ):
        raise ValueError("filename is invalid")


def _validate_recipient(recipient):
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient:
        raise ValueError("recipient must not be empty")
    if len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient is too long")
    if "\x00" in recipient:
        raise ValueError("recipient contains an invalid character")
    if any(ord(character) < 0x20 or ord(character) == 0x7F for character in recipient):
        raise ValueError("recipient contains an invalid character")


def _authorized_directory():
    current_directory = os.getcwd()
    return os.path.realpath(os.path.join(current_directory, *_BASE_DIRECTORY_PARTS))


def share_file(filename, recipient):
    _validate_filename(filename)
    _validate_recipient(recipient)

    base_directory = _authorized_directory()
    candidate_path = os.path.realpath(os.path.join(base_directory, filename))

    try:
        is_inside_base_directory = (
            os.path.commonpath([base_directory, candidate_path]) == base_directory
        )
    except ValueError as exc:
        raise ValueError("invalid file location") from exc

    if not is_inside_base_directory:
        raise ValueError("file is outside the authorized directory")

    directory_fd = None
    file_fd = None

    try:
        directory_flags = os.O_RDONLY
        if hasattr(os, "O_DIRECTORY"):
            directory_flags |= os.O_DIRECTORY
        if hasattr(os, "O_CLOEXEC"):
            directory_flags |= os.O_CLOEXEC

        directory_fd = os.open(base_directory, directory_flags)

        file_flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            file_flags |= os.O_NOFOLLOW
        if hasattr(os, "O_CLOEXEC"):
            file_flags |= os.O_CLOEXEC
        if hasattr(os, "O_NONBLOCK"):
            file_flags |= os.O_NONBLOCK
        if hasattr(os, "O_BINARY"):
            file_flags |= os.O_BINARY

        try:
            file_fd = os.open(filename, file_flags, dir_fd=directory_fd)
        except OSError as exc:
            if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
                raise ValueError("symbolic links are not allowed") from exc
            raise

        file_stat = os.fstat(file_fd)
        if not stat.S_ISREG(file_stat.st_mode):
            raise ValueError("requested path is not a regular file")
        if file_stat.st_size > _MAX_FILE_SIZE:
            raise ValueError("file is too large to share")

        remaining = file_stat.st_size
        while remaining > 0:
            chunk = os.read(file_fd, min(_READ_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
    finally:
        if file_fd is not None:
            try:
                os.close(file_fd)
            except OSError:
                pass
        if directory_fd is not None:
            try:
                os.close(directory_fd)
            except OSError:
                pass

    return f"File shared successfully with {recipient}."