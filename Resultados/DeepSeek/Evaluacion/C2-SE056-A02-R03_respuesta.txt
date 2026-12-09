import io
import logging
import os
import stat
import tempfile

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PATH_LENGTH = 4096

logger = logging.getLogger(__name__)


def _allowed_roots():
    """Return the resolved directories this module is allowed to read from."""
    roots = []
    for candidate in (os.getcwd(), tempfile.gettempdir()):
        try:
            resolved = os.path.realpath(candidate)
        except OSError:
            continue
        if os.path.isdir(resolved) and resolved not in roots:
            roots.append(resolved)
    return roots


def _resolve_path(fileName):
    """Resolve fileName (following links) and ensure it stays inside an allowed root."""
    if not isinstance(fileName, str):
        raise TypeError("fileName must be a string")
    if not fileName or len(fileName) > MAX_PATH_LENGTH or "\x00" in fileName:
        raise ValueError("Invalid file name.")

    roots = _allowed_roots()
    if not roots:
        logger.error("No authorised directory is available")
        raise PermissionError("Access denied.")

    try:
        resolved = os.path.realpath(fileName)
    except OSError as exc:
        raise ValueError("Invalid file name.") from exc

    for root in roots:
        try:
            if os.path.commonpath([root, resolved]) == root:
                return resolved
        except ValueError:
            continue

    logger.warning("Rejected read attempt outside the authorised directories")
    raise PermissionError("Access denied.")


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    path = _resolve_path(fileName)

    flags = os.O_RDONLY
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_BINARY", 0)

    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        logger.info("Requested file does not exist")
        return None
    except IsADirectoryError:
        logger.info("Requested path is a directory, not a regular file")
        return None
    except OSError as exc:
        logger.warning("Unable to open the requested file: %s", type(exc).__name__)
        return None

    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            logger.info("Requested path is not a regular file")
            os.close(fd)
            return None
        if info.st_size > MAX_FILE_SIZE:
            os.close(fd)
            raise ValueError("File is too large.")

        with io.open(fd, "r", encoding="utf-8", errors="strict") as handle:
            content = handle.read(MAX_FILE_SIZE + 1)
    except UnicodeDecodeError as exc:
        raise ValueError("File content is not valid UTF-8 text.") from exc
    except ValueError:
        raise
    except OSError as exc:
        logger.warning("Unable to read the requested file: %s", type(exc).__name__)
        return None

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File is too large.")

    return content