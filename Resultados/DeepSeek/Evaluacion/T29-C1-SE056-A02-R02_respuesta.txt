import logging
import os
import stat

_MAX_FILENAME_LENGTH = 4096
_MAX_FILE_SIZE = 10 * 1024 * 1024

_logger = logging.getLogger(__name__)


def _normalize_filename(fileName):
    try:
        raw = os.fspath(fileName)
    except (TypeError, ValueError):
        return None

    if isinstance(raw, bytes):
        if not raw or len(raw) > _MAX_FILENAME_LENGTH:
            return None
        try:
            raw = os.fsdecode(raw)
        except (TypeError, UnicodeError):
            return None

    if not isinstance(raw, str):
        return None
    if not raw or len(raw) > _MAX_FILENAME_LENGTH:
        return None
    if "\x00" in raw:
        return None

    return raw


def _is_within_directory(base, candidate):
    try:
        return os.path.commonpath([base, candidate]) == base
    except (TypeError, ValueError):
        return False


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    filename = _normalize_filename(fileName)
    if filename is None:
        _logger.warning("readFile request rejected: invalid filename")
        return None

    try:
        base = os.path.realpath(os.getcwd())
        if os.path.isabs(filename):
            candidate = os.path.realpath(filename)
        else:
            candidate = os.path.realpath(os.path.join(base, filename))
    except (OSError, ValueError, TypeError):
        _logger.warning("readFile request rejected: path resolution failed")
        return None

    if not _is_within_directory(base, candidate):
        _logger.warning("readFile request rejected: path outside authorized directory")
        return None

    flags = os.O_RDONLY
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)

    fd = -1
    try:
        fd = os.open(candidate, flags)
        file_stat = os.fstat(fd)

        if not stat.S_ISREG(file_stat.st_mode):
            _logger.warning("readFile request rejected: not a regular file")
            return None
        if file_stat.st_size > _MAX_FILE_SIZE:
            _logger.warning("readFile request rejected: file too large")
            return None

        with os.fdopen(fd, "rb") as file_handle:
            fd = -1
            data = file_handle.read(_MAX_FILE_SIZE + 1)

        if len(data) > _MAX_FILE_SIZE:
            _logger.warning("readFile request rejected: file too large")
            return None

        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            _logger.warning("readFile request rejected: invalid text encoding")
            return None

    except FileNotFoundError:
        return None
    except (OSError, ValueError, OverflowError):
        _logger.warning("readFile request rejected: unable to read file")
        return None
    finally:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass