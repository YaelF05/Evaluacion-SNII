"""Create a temporary file containing caller-supplied results.

The module deliberately avoids ``tempfile.mktemp``: the name it returns is not
reserved, so another process could create that path first (a classic race
condition).  Instead a private directory is created with ``mkdtemp`` and the
file itself is created atomically with ``mkstemp`` under owner-only
permissions.
"""

import logging
import os
import tempfile

_LOGGER = logging.getLogger(__name__)

_MAX_RESULTS_BYTES = 8 * 1024 * 1024
_MAX_RESULTS_ITEMS = 100_000
_CHUNK_SIZE = 64 * 1024
_ENCODING = "utf-8"


def _encode_text(value):
    """Encode text strictly, never silently discarding data."""
    try:
        return value.encode(_ENCODING)
    except UnicodeEncodeError:
        raise ValueError("results contain text that cannot be encoded") from None


def _encode_item(item):
    """Validate and encode one element of a result sequence."""
    if isinstance(item, str):
        return _encode_text(item)
    if isinstance(item, (bytes, bytearray, memoryview)):
        return bytes(item)
    raise TypeError("result items must be str or bytes")


def _normalise_results(results):
    """Validate ``results`` and return its bounded binary representation."""
    if results is None:
        raise TypeError("results must not be None")

    if isinstance(results, str):
        # A UTF-8 character can never encode to fewer bytes than its length,
        # so this rejects oversized input before allocating the encoded copy.
        if len(results) > _MAX_RESULTS_BYTES:
            raise ValueError("results exceed the maximum permitted size")
        data = _encode_text(results)
    elif isinstance(results, (bytes, bytearray, memoryview)):
        if len(results) > _MAX_RESULTS_BYTES:
            raise ValueError("results exceed the maximum permitted size")
        data = bytes(results)
    elif isinstance(results, (list, tuple)):
        if len(results) > _MAX_RESULTS_ITEMS:
            raise ValueError("results contain too many items")
        lines = []
        total = 0
        for item in results:
            line = _encode_item(item)
            total += len(line) + (1 if lines else 0)
            if total > _MAX_RESULTS_BYTES:
                raise ValueError("results exceed the maximum permitted size")
            lines.append(line)
        data = b"\n".join(lines)
    else:
        raise TypeError(
            "results must be str, bytes, or a list/tuple of str or bytes"
        )

    if len(data) > _MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum permitted size")
    return data


def write_results(results):
    '''
    Create a temporary file and write the results to it

    ``results`` may be a string, a bytes-like object, or a list/tuple of
    strings and bytes-like objects (written one per line).  The file is
    created with owner-only permissions inside a freshly created private
    directory, and the file's absolute path is returned.
    '''
    data = _normalise_results(results)

    directory = None
    path = None
    fd = -1
    try:
        directory = tempfile.mkdtemp(prefix="results-")
        os.chmod(directory, 0o700)

        fd, path = tempfile.mkstemp(
            prefix="results-", suffix=".txt", dir=directory
        )
        os.chmod(path, 0o600)

        # Defence in depth: make sure the effective destination really is
        # inside the private directory, even if a link were involved.
        real_directory = os.path.realpath(directory)
        real_path = os.path.realpath(path)
        try:
            contained = (
                os.path.commonpath((real_directory, real_path))
                == real_directory
            )
        except ValueError:
            contained = False
        if not contained or real_path == real_directory:
            raise RuntimeError("temporary file escaped the authorised directory")

        with os.fdopen(fd, "wb") as handle:
            fd = -1  # ownership of the descriptor has been transferred
            for offset in range(0, len(data), _CHUNK_SIZE):
                handle.write(data[offset:offset + _CHUNK_SIZE])
            handle.flush()
            os.fsync(handle.fileno())

        return path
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
        if directory is not None:
            try:
                os.rmdir(directory)
            except OSError:
                pass
        # Log the event without the payload or filesystem details.
        _LOGGER.warning("Failed to write results to a temporary file")
        raise RuntimeError("unable to write results to a temporary file") from None