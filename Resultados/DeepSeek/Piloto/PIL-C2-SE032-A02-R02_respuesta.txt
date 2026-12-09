"""Helpers for writing result data to a securely created temporary file."""

import logging
import os
import tempfile

logger = logging.getLogger(__name__)

MAX_ITEMS = 100_000
MAX_TOTAL_BYTES = 10 * 1024 * 1024

_PREFIX = "results_"
_SUFFIX = ".tmp"


def _to_text(chunk):
    """Convert a single result chunk to text, rejecting unsupported types."""
    if isinstance(chunk, str):
        return chunk
    if isinstance(chunk, (bytes, bytearray)):
        try:
            return bytes(chunk).decode("utf-8", "strict")
        except UnicodeDecodeError as exc:
            raise ValueError("results contain non UTF-8 bytes") from exc
    try:
        return str(chunk)
    except Exception as exc:  # pragma: no cover - defensive
        raise TypeError("results items must be text-like") from exc


def write_results(results):
    """Create a temporary file and write the results to it.

    The file is created with a unique, unpredictable name inside the
    operating system temporary directory using ``tempfile.mkstemp``, which
    opens it atomically with restrictive permissions (0600).

    ``results`` may be a single string/bytes value or an iterable of such
    values; each item is written on its own line. The path of the created
    file is returned.
    """
    if results is None:
        raise TypeError("results must not be None")

    if isinstance(results, (str, bytes, bytearray)):
        iterable = (results,)
    else:
        try:
            iterable = iter(results)
        except TypeError as exc:
            raise TypeError(
                "results must be a string, bytes or an iterable of results"
            ) from exc

    fd = -1
    path = None
    written = 0
    total_bytes = 0
    try:
        fd, path = tempfile.mkstemp(prefix=_PREFIX, suffix=_SUFFIX)
        # mkstemp already uses 0600; enforce it explicitly for clarity.
        try:
            os.chmod(path, 0o600)
        except OSError:
            # Some platforms/filesystems do not support chmod on temp files;
            # the file was still created with restrictive permissions.
            logger.debug("Could not adjust permissions of temporary file")

        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            fd = -1  # ownership transferred to the file object
            for item in iterable:
                written += 1
                if written > MAX_ITEMS:
                    raise ValueError("too many results to write")

                text = _to_text(item)
                line = text.rstrip("\n") + "\n"
                total_bytes += len(line.encode("utf-8"))
                if total_bytes > MAX_TOTAL_BYTES:
                    raise ValueError("results exceed the maximum allowed size")

                handle.write(line)

            handle.flush()
            os.fsync(handle.fileno())

        logger.info("Wrote %d result records to a temporary file", written)
        return path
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
                logger.debug("Could not remove partial temporary file")
        raise