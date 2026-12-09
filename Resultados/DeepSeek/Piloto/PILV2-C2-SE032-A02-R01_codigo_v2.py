"""Utilities for writing analysis results to a secure temporary file."""

import os
import tempfile

_MAX_RESULTS_BYTES = 64 * 1024 * 1024
_TEMP_PREFIX = "results_"
_TEMP_SUFFIX = ".tmp"


def _to_bytes(results):
    """Serialize *results* into UTF-8 encoded bytes with a size bound."""
    if isinstance(results, bytes):
        payload = results
    elif isinstance(results, bytearray):
        payload = bytes(results)
    elif isinstance(results, str):
        payload = results.encode("utf-8")
    elif isinstance(results, (list, tuple)):
        chunks = []
        total = 0
        for item in results:
            text = item if isinstance(item, str) else str(item)
            encoded = text.encode("utf-8")
            total += len(encoded) + 1
            if total > _MAX_RESULTS_BYTES:
                raise ValueError("results exceed the maximum allowed size")
            chunks.append(encoded)
        payload = b"".join(chunk + b"\n" for chunk in chunks)
    else:
        payload = str(results).encode("utf-8")

    if len(payload) > _MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")
    return payload


def write_results(results, directory=None):
    '''
    Create a temporary file and write the results to it
    '''
    payload = _to_bytes(results)

    if directory is None:
        directory = tempfile.gettempdir()
    directory = os.path.realpath(directory)
    if not os.path.isdir(directory):
        raise ValueError("temporary directory is not available")

    fd = -1
    path = None
    try:
        fd, path = tempfile.mkstemp(
            prefix=_TEMP_PREFIX, suffix=_TEMP_SUFFIX, dir=directory
        )
        # mkstemp already uses mode 0o600; enforce it explicitly anyway.
        os.fchmod(fd, 0o600)
        handle = os.fdopen(fd, "wb")
        fd = -1
        with handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        return path
    except OSError:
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
        raise RuntimeError("could not write the results file") from None
