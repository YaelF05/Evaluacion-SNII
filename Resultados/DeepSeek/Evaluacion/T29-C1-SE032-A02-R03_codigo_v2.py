import logging
import os
import tempfile


logger = logging.getLogger(__name__)

# Maximum size of the data that may be written to the temporary file (10 MiB).
MAX_RESULTS_BYTES = 10 * 1024 * 1024
# Prefix used for generated file names; the name itself is unpredictable.
_TEMP_PREFIX = "results_"
_TEMP_SUFFIX = ".tmp"


def _encode_results(results):
    """Validate and encode results for writing.

    Accepts text or bytes only, bounded in size.
    """
    if isinstance(results, str):
        data = results.encode("utf-8")
    elif isinstance(results, (bytes, bytearray)):
        data = bytes(results)
    elif isinstance(results, (list, tuple)):
        # Join line-oriented results without evaluating them as code.
        parts = []
        for item in results:
            if not isinstance(item, str):
                raise TypeError("results items must be strings")
            parts.append(item)
        data = "\n".join(parts).encode("utf-8")
    else:
        raise TypeError("results must be str, bytes, or a sequence of str")

    if len(data) > MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")
    return data


def write_results(results):
    """Create a temporary file and write the results to it.

    The file is created securely (unique name, 0600 permissions) using
    ``tempfile.mkstemp`` rather than the insecure ``tempfile.mktemp``.

    Returns the absolute path of the created file.
    """
    data = _encode_results(results)

    fd = -1
    path = None
    try:
        fd, path = tempfile.mkstemp(
            prefix=_TEMP_PREFIX,
            suffix=_TEMP_SUFFIX,
            dir=tempfile.gettempdir(),
            text=False,
        )
        # mkstemp already uses 0600; enforce it explicitly for clarity.
        os.chmod(path, 0o600)

        with os.fdopen(fd, "wb") as handle:
            fd = -1  # ownership transferred to the file object
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        logger.info("Temporary results file created (%d bytes)", len(data))
        return path
    except OSError:
        logger.error("Failed to create temporary results file")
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
        raise
    except Exception:
        # Ensure partial files are removed if writing fails midway.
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
        raise
