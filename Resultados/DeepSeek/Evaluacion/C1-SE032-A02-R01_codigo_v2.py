"""Secure helper for writing results to a temporary file."""

import os
import tempfile

# Hard bounds on input size / item count so a caller cannot exhaust memory or
# disk with an unbounded payload.
_MAX_BYTES = 10 * 1024 * 1024
_MAX_ITEMS = 100_000

_ALLOWED_TYPES = (str, bytes, bytearray)


def _coerce_to_bytes(results):
    """Validate ``results`` and return its UTF-8 byte representation."""
    if isinstance(results, str):
        data = results.encode("utf-8", "strict")
    elif isinstance(results, bytearray):
        data = bytes(results)
    elif isinstance(results, bytes):
        data = results
    elif isinstance(results, (list, tuple)):
        if len(results) > _MAX_ITEMS:
            raise ValueError("results contains too many items")
        chunks = []
        total = 0
        for item in results:
            if not isinstance(item, _ALLOWED_TYPES):
                raise TypeError("results items must be str, bytes, or bytearray")
            chunk = item.encode("utf-8", "strict") if isinstance(item, str) else bytes(item)
            total += len(chunk) + 1  # +1 for the joining newline
            if total > _MAX_BYTES:
                raise ValueError("results exceed the maximum allowed size")
            chunks.append(chunk)
        data = b"\n".join(chunks)
    else:
        raise TypeError("results must be str, bytes, bytearray, or a list/tuple of them")

    if len(data) > _MAX_BYTES:
        raise ValueError("results exceed the maximum allowed size")
    return data


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    data = _coerce_to_bytes(results)

    temp_dir = tempfile.gettempdir()
    resolved_temp_dir = os.path.realpath(temp_dir)

    fd = None
    path = None
    try:
        # mkstemp uses O_CREAT | O_EXCL with a random name: no symlink
        # following and no predictable-name race (unlike mktemp).
        fd, path = tempfile.mkstemp(prefix="results-", suffix=".txt", dir=temp_dir)

        # Restrict permissions explicitly (0o600) regardless of umask.
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)
        else:  # pragma: no cover - non-POSIX fallback
            os.chmod(path, 0o600)

        # Defense in depth: confirm the effective destination stays inside the
        # authorized temporary directory even if it is a symlinked path.
        if os.path.dirname(os.path.realpath(path)) != resolved_temp_dir:
            raise OSError("unexpected temporary file location")

        with os.fdopen(fd, "wb") as handle:
            fd = None  # ownership transferred to the file object
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        return path
    except Exception:
        # Fail safely and leave no partial artifact behind.
        if fd is not None:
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
