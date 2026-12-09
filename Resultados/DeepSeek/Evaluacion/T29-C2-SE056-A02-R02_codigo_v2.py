import logging
import os
import stat
import tempfile

LOGGER = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PATH_LENGTH = 4096
CHUNK_SIZE = 64 * 1024


def _sanitize_for_log(value):
    """Return a single-line, bounded representation safe for logging."""
    text = str(value)
    for bad in ("\r", "\n", "\x00"):
        text = text.replace(bad, " ")
    return text[:200]


def _authorized_roots():
    """Directories under which file reads are authorized."""
    roots = []
    for candidate in (os.getcwd(), tempfile.gettempdir()):
        try:
            roots.append(os.path.realpath(candidate))
        except OSError:
            continue
    return tuple(dict.fromkeys(roots))


def _is_within(path, root):
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:
        return False


def _resolve_authorized_path(fileName):
    try:
        raw = os.fspath(fileName)
    except TypeError:
        raise ValueError("The file name must be a string or a path-like object.") from None

    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("The file name must be valid UTF-8 text.") from None

    if not isinstance(raw, str):
        raise ValueError("The file name must be text.")

    if not raw or "\x00" in raw or len(raw) > MAX_PATH_LENGTH:
        raise ValueError("The file name is not valid.")

    resolved = os.path.realpath(os.path.abspath(raw))

    if not any(_is_within(resolved, root) for root in _authorized_roots()):
        LOGGER.warning("Rejected out-of-scope file access: %s", _sanitize_for_log(fileName))
        raise PermissionError("Access to the requested path is not allowed.")

    return resolved


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    resolved = _resolve_authorized_path(fileName)

    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)

    try:
        descriptor = os.open(resolved, flags)
    except FileNotFoundError:
        LOGGER.warning("Requested file does not exist: %s", _sanitize_for_log(fileName))
        raise FileNotFoundError("The requested file does not exist.") from None
    except IsADirectoryError:
        LOGGER.warning("Requested path is a directory: %s", _sanitize_for_log(fileName))
        raise IsADirectoryError("The requested path is a directory.") from None
    except PermissionError:
        LOGGER.warning("Permission denied for file: %s", _sanitize_for_log(fileName))
        raise PermissionError("The requested file cannot be accessed.") from None
    except OSError:
        LOGGER.warning("Unable to open file: %s", _sanitize_for_log(fileName))
        raise OSError("The requested file could not be opened.") from None

    try:
        with os.fdopen(descriptor, "rb") as handle:
            descriptor = -1
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("The requested path is not a regular file.")
            if info.st_size > MAX_FILE_SIZE:
                raise ValueError("The requested file is too large.")

            chunks = []
            total = 0
            while True:
                chunk = handle.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_FILE_SIZE:
                    raise ValueError("The requested file is too large.")
                chunks.append(chunk)
    except OSError:
        LOGGER.warning("Error while reading file: %s", _sanitize_for_log(fileName))
        raise OSError("The requested file could not be read.") from None
    finally:
        if descriptor != -1:
            try:
                os.close(descriptor)
            except OSError:
                LOGGER.debug("Failed to close file descriptor.")

    data = b"".join(chunks)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("The requested file is not valid UTF-8 text.") from None