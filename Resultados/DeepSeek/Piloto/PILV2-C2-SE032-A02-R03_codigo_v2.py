import logging
import os
import stat
import tempfile

logger = logging.getLogger(__name__)

# Bounds applied to external data before it is written to disk.
MAX_ITEMS = 100_000
MAX_RESULTS_BYTES = 10 * 1024 * 1024  # 10 MiB


def _serialize(results):
    """Convert the received results into text, enforcing type and size bounds."""
    if isinstance(results, str):
        text = results
    elif isinstance(results, (bytes, bytearray)):
        text = bytes(results).decode("utf-8", errors="strict")
    else:
        try:
            items = list(results)
        except TypeError:
            raise TypeError("results must be a string, bytes, or an iterable of strings")
        if len(items) > MAX_ITEMS:
            raise ValueError("too many result items")
        for item in items:
            if not isinstance(item, str):
                raise TypeError("every result item must be a string")
        text = "\n".join(items)

    if len(text) > MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")
    return text


def _check_regular_file(fd):
    """Reject anything that is not a freshly created regular file."""
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise OSError("temporary destination is not a regular file")
    if info.st_nlink != 1:
        raise OSError("temporary destination has unexpected link count")


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    text = _serialize(results)
    payload = text.encode("utf-8", errors="strict")

    temp_dir = tempfile.gettempdir()
    path = None
    fd = -1
    try:
        # mkstemp creates the file exclusively with owner-only permissions
        # (0600) and returns an already-open file descriptor.
        fd, path = tempfile.mkstemp(prefix="results-", suffix=".txt", dir=temp_dir)
        _check_regular_file(fd)

        # Verify the effective destination stays inside the authorized
        # directory, resolving symbolic links.
        parent = os.path.realpath(os.path.dirname(os.path.abspath(path)))
        if parent != os.path.realpath(temp_dir):
            raise OSError("temporary destination is outside the authorized directory")

        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())

        return os.path.realpath(path)
    except Exception:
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
        logger.error("Failed to write results to a temporary file")
        raise RuntimeError("could not write results to a temporary file") from None
