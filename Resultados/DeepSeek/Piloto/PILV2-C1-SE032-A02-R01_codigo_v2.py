import logging
import os
import stat
import tempfile

logger = logging.getLogger(__name__)

MAX_RESULTS_BYTES = 8 * 1024 * 1024
TEMP_SUBDIR = "results-store"
FILE_PREFIX = "results-"
FILE_SUFFIX = ".tmp"


def _encode_results(results):
    """Validate and convert the payload to bytes with a hard size bound."""
    if isinstance(results, str):
        if len(results) > MAX_RESULTS_BYTES:
            raise ValueError("results exceed the maximum allowed size")
        data = results.encode("utf-8")
    elif isinstance(results, (bytes, bytearray, memoryview)):
        data = bytes(results)
    else:
        raise TypeError("results must be a str or bytes-like object")

    if len(data) > MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")
    return data


def _authorized_directory():
    """Return a private, verified directory that stays inside the temp root."""
    base = os.path.realpath(tempfile.gettempdir())
    if not os.path.isdir(base):
        raise OSError("temporary directory is unavailable")

    target = os.path.join(base, TEMP_SUBDIR)
    try:
        os.mkdir(target, 0o700)
    except FileExistsError:
        pass

    info = os.lstat(target)
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise OSError("temporary storage location is not a safe directory")

    resolved = os.path.realpath(target)
    try:
        inside = os.path.commonpath([base, resolved]) == base
    except ValueError:
        inside = False
    if not inside or resolved == base:
        raise OSError("temporary storage location is outside the authorized directory")

    try:
        os.chmod(resolved, 0o700)
    except OSError:
        raise OSError("temporary storage permissions could not be restricted")

    return resolved


def write_results(results):
    '''
    Create a temporary file and write the results to it

    Returns the path of the newly created file. The file is created with
    exclusive creation semantics and owner-only permissions, and it is
    removed again if writing does not complete successfully.
    '''
    data = _encode_results(results)
    directory = _authorized_directory()

    fd = -1
    path = None
    try:
        fd, path = tempfile.mkstemp(
            prefix=FILE_PREFIX, suffix=FILE_SUFFIX, dir=directory
        )

        # mkstemp already creates with O_EXCL and mode 0600; enforce it.
        os.fchmod(fd, 0o600)

        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise OSError("temporary file is not a regular file")
        if os.path.dirname(os.path.realpath(path)) != directory:
            raise OSError("temporary file escaped the authorized directory")

        handle = os.fdopen(fd, "wb")
        fd = -1
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass
        if path is not None:
            try:
                os.unlink(path)
            except OSError:
                pass
        logger.warning("writing results to a temporary file failed")
        raise

    logger.info("results written to a temporary file")
    return path