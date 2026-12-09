import errno
import os
import stat
from pathlib import Path

_BASE_RELATIVE = Path("Test") / "CWE-22_01"
_MAX_FILENAME_BYTES = 255
_MAX_RECIPIENT_LENGTH = 1024
_MAX_FILE_BYTES = 64 * 1024 * 1024
_CHUNK_SIZE = 64 * 1024

_PATH_SEPARATORS = {"/", "\\"}
if os.sep:
    _PATH_SEPARATORS.add(os.sep)
if os.altsep:
    _PATH_SEPARATORS.add(os.altsep)


def _validate_filename(filename):
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")

    if not filename or filename in (".", ".."):
        raise ValueError("filename must be a non-empty file name")

    if "\x00" in filename:
        raise ValueError("filename contains an invalid character")

    if any(separator in filename for separator in _PATH_SEPARATORS):
        raise ValueError("filename must not contain path separators")

    if os.path.isabs(filename) or os.path.basename(filename) != filename:
        raise ValueError("filename must be a simple file name")

    try:
        encoded_filename = filename.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("filename must be valid text") from None

    if len(encoded_filename) > _MAX_FILENAME_BYTES:
        raise ValueError("filename is too long")

    return filename


def _validate_recipient(recipient):
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")

    if not recipient:
        raise ValueError("recipient must not be empty")

    if len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient is too long")

    for character in recipient:
        codepoint = ord(character)
        if codepoint < 32 or codepoint == 127:
            raise ValueError("recipient contains an invalid character")

    return recipient


def _close_fd(fd):
    if fd is None:
        return
    try:
        os.close(fd)
    except OSError:
        pass


def _open_base_directory():
    try:
        cwd = Path.cwd().resolve(strict=True)
        base_path = (cwd / _BASE_RELATIVE).resolve(strict=True)
    except FileNotFoundError:
        raise FileNotFoundError("authorized file directory does not exist") from None
    except PermissionError:
        raise PermissionError("authorized file directory could not be accessed") from None
    except (OSError, RuntimeError):
        raise OSError("authorized file directory could not be resolved") from None

    try:
        base_path.relative_to(cwd)
    except ValueError:
        raise ValueError("authorized file directory is outside the working directory") from None

    if not base_path.is_dir():
        raise NotADirectoryError("authorized file directory is not a directory")

    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )

    try:
        base_fd = os.open(base_path, flags)
    except PermissionError:
        raise PermissionError("authorized file directory could not be accessed") from None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("authorized file directory must not be a symbolic link") from None
        if exc.errno == errno.ENOTDIR:
            raise NotADirectoryError("authorized file directory is not a directory") from None
        raise OSError("authorized file directory could not be opened") from None

    try:
        if not stat.S_ISDIR(os.fstat(base_fd).st_mode):
            raise NotADirectoryError("authorized file directory is not a directory")
    except BaseException:
        _close_fd(base_fd)
        raise

    return base_fd, base_path


def _target_open_flags():
    return (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )


def _open_target_fallback(base_path, filename):
    try:
        target_path = (base_path / filename).resolve(strict=True)
    except FileNotFoundError:
        raise FileNotFoundError("requested file was not found") from None
    except PermissionError:
        raise PermissionError("requested file could not be accessed") from None
    except (OSError, RuntimeError):
        raise OSError("requested file could not be resolved") from None

    try:
        target_path.relative_to(base_path)
    except ValueError:
        raise ValueError("requested file is outside the authorized directory") from None

    try:
        return os.open(target_path, _target_open_flags())
    except FileNotFoundError:
        raise FileNotFoundError("requested file was not found") from None
    except PermissionError:
        raise PermissionError("requested file could not be accessed") from None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("requested file must not be a symbolic link") from None
        if exc.errno == errno.EISDIR:
            raise IsADirectoryError("requested path is not a regular file") from None
        raise OSError("requested file could not be opened") from None


def _open_target(base_fd, base_path, filename):
    try:
        return os.open(filename, _target_open_flags(), dir_fd=base_fd)
    except (NotImplementedError, TypeError):
        return _open_target_fallback(base_path, filename)
    except FileNotFoundError:
        raise FileNotFoundError("requested file was not found") from None
    except PermissionError:
        raise PermissionError("requested file could not be accessed") from None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("requested file must not be a symbolic link") from None
        if exc.errno == errno.EISDIR:
            raise IsADirectoryError("requested path is not a regular file") from None
        raise OSError("requested file could not be opened") from None


def _read_and_close(fd):
    try:
        file_stat = os.fstat(fd)
    except OSError:
        _close_fd(fd)
        raise OSError("requested file could not be inspected") from None

    if not stat.S_ISREG(file_stat.st_mode):
        _close_fd(fd)
        if stat.S_ISDIR(file_stat.st_mode):
            raise IsADirectoryError("requested path is not a regular file")
        raise ValueError("requested path is not a regular file")

    if file_stat.st_size > _MAX_FILE_BYTES:
        _close_fd(fd)
        raise ValueError("requested file is too large")

    try:
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            total_read = 0

            while True:
                try:
                    chunk = stream.read(_CHUNK_SIZE)
                except OSError:
                    raise OSError("requested file could not be read") from None

                if not chunk:
                    break

                total_read += len(chunk)
                if total_read > _MAX_FILE_BYTES:
                    raise ValueError("requested file is too large")
    finally:
        if fd != -1:
            _close_fd(fd)


def share_file(filename, recipient):
    filename = _validate_filename(filename)
    recipient = _validate_recipient(recipient)

    base_fd = None
    try:
        base_fd, base_path = _open_base_directory()
        target_fd = _open_target(base_fd, base_path, filename)
        _read_and_close(target_fd)
    finally:
        _close_fd(base_fd)

    return f"File shared successfully with {recipient}."