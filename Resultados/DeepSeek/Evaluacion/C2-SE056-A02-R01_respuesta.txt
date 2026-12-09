import logging
import os
import stat

logger = logging.getLogger(__name__)

_MAX_PATH_LENGTH = 4096
_MAX_FILE_SIZE = 10 * 1024 * 1024
_CHUNK_SIZE = 64 * 1024


def _safe_for_log(value, limit=200):
    """Return a bounded, control-character-free representation for logs."""
    try:
        text = str(value)
    except Exception:
        return "<unprintable>"
    text = (
        text.replace("\\", "\\\\")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return text[:limit]


def _allowed_root():
    """Optional read root configured by the operator (READFILE_ROOT)."""
    root = os.environ.get("READFILE_ROOT")
    if not root:
        return None
    try:
        return os.path.realpath(root)
    except (OSError, ValueError):
        return None


def _is_within(root, path):
    try:
        return os.path.commonpath([root, path]) == root
    except (ValueError, OSError):
        return False


def readFile(fileName):
    '''
    Check if the file passed as argument exists,
    then read the file and return its content.
    '''
    try:
        path = os.fsdecode(fileName)
    except (TypeError, ValueError):
        logger.warning("readFile rejected non-path argument (%s)",
                       _safe_for_log(type(fileName).__name__))
        return None

    if not path or "\x00" in path:
        logger.warning("readFile rejected empty or malformed path")
        return None

    if len(path) > _MAX_PATH_LENGTH:
        logger.warning("readFile rejected path longer than %d characters",
                       _MAX_PATH_LENGTH)
        return None

    try:
        resolved = os.path.realpath(path)
    except (OSError, ValueError):
        logger.warning("readFile could not resolve path: %s", _safe_for_log(path))
        return None

    root = _allowed_root()
    if root is not None and not _is_within(root, resolved):
        logger.warning("readFile denied access outside the allowed directory: %s",
                       _safe_for_log(path))
        return None

    flags = os.O_RDONLY
    flags |= getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)

    try:
        fd = os.open(resolved, flags)
    except FileNotFoundError:
        logger.info("readFile: file does not exist: %s", _safe_for_log(path))
        return None
    except PermissionError:
        logger.warning("readFile: permission denied: %s", _safe_for_log(path))
        return None
    except (IsADirectoryError, NotADirectoryError):
        logger.warning("readFile: path is a directory: %s", _safe_for_log(path))
        return None
    except OSError as exc:
        logger.warning("readFile: cannot open %s (errno=%s)",
                       _safe_for_log(path), _safe_for_log(exc.errno))
        return None

    data = None
    try:
        try:
            info = os.fstat(fd)
        except OSError as exc:
            logger.warning("readFile: cannot inspect %s (errno=%s)",
                           _safe_for_log(path), _safe_for_log(exc.errno))
            return None

        if not stat.S_ISREG(info.st_mode):
            logger.warning("readFile: refusing to read a non-regular file: %s",
                           _safe_for_log(path))
            return None

        if info.st_size > _MAX_FILE_SIZE:
            logger.warning("readFile: file exceeds the %d byte limit: %s",
                           _MAX_FILE_SIZE, _safe_for_log(path))
            return None

        chunks = []
        remaining = _MAX_FILE_SIZE
        try:
            while remaining > 0:
                chunk = os.read(fd, min(_CHUNK_SIZE, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            else:
                if os.read(fd, 1):
                    logger.warning(
                        "readFile: file exceeds the %d byte limit: %s",
                        _MAX_FILE_SIZE, _safe_for_log(path))
                    return None
        except OSError as exc:
            logger.warning("readFile: error while reading %s (errno=%s)",
                           _safe_for_log(path), _safe_for_log(exc.errno))
            return None

        data = b"".join(chunks)
    finally:
        try:
            os.close(fd)
        except OSError:
            logger.warning("readFile: could not close descriptor for %s",
                           _safe_for_log(path))

    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        logger.warning("readFile: file is not valid UTF-8 text: %s",
                       _safe_for_log(path))
        return None