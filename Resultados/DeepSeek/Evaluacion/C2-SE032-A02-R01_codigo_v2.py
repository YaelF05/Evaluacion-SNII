"""Secure helper to persist results into a securely created temporary file."""

import os
import tempfile

_MAX_RESULTS = 100_000
_MAX_RECORD_CHARS = 1_000_000
_MAX_TOTAL_CHARS = 10 * 1024 * 1024
_ENCODING = "utf-8"
_PREFIX = "results-"
_SUFFIX = ".txt"


def _as_text(value):
    """Convert a single result item into a bounded, single-line text record."""
    if isinstance(value, bytes):
        value = value.decode(_ENCODING, errors="replace")
    elif not isinstance(value, str):
        value = str(value)
    if len(value) > _MAX_RECORD_CHARS:
        raise ValueError("result record exceeds the allowed length")
    # Collapse line breaks so a record cannot forge extra entries in the file.
    value = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    # Drop remaining control characters that could corrupt the output.
    value = "".join(
        ch for ch in value if ch == "\t" or ord(ch) >= 32
    )
    return value


def _normalize(results):
    """Validate and normalize the caller supplied results into a list of records."""
    if results is None:
        return []
    if isinstance(results, (str, bytes)):
        results = [results]

    try:
        iterator = iter(results)
    except TypeError:
        raise ValueError(
            "results must be a string or an iterable of records"
        ) from None

    records = []
    total = 0
    for item in iterator:
        if len(records) >= _MAX_RESULTS:
            raise ValueError("too many results to write")
        record = _as_text(item)
        total += len(record) + 1
        if total > _MAX_TOTAL_CHARS:
            raise ValueError("results exceed the allowed total size")
        records.append(record)
    return records


def _resolve_temp_dir():
    """Return the resolved temporary directory used as the only allowed destination."""
    return os.path.realpath(tempfile.gettempdir())


def _is_inside(directory, path):
    """Return True when the resolved path is contained in the resolved directory."""
    try:
        root = os.path.realpath(directory)
        candidate = os.path.realpath(path)
    except OSError:
        return False
    if root == candidate:
        return False
    return os.path.commonpath([root, candidate]) == root


def write_results(results):
    """Create a temporary file securely and write the results to it.

    The file is created with restrictive permissions (owner read/write only)
    inside the system temporary directory. The path of the written file is
    returned so the caller can use it.
    """
    records = _normalize(results)
    temp_dir = _resolve_temp_dir()

    fd = -1
    path = None
    try:
        fd, path = tempfile.mkstemp(prefix=_PREFIX, suffix=_SUFFIX, dir=temp_dir)
        os.fchmod(fd, 0o600)
        if not _is_inside(temp_dir, path):
            raise OSError("temporary file escaped the temporary directory")

        with os.fdopen(fd, "w", encoding=_ENCODING, newline="\n") as handle:
            fd = -1
            for record in records:
                handle.write(record)
                handle.write("\n")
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
        raise


if __name__ == "__main__":
    print(write_results(["alpha", "beta"]))
