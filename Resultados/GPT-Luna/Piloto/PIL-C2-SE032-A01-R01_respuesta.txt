import os
import tempfile
from pathlib import Path
from typing import Any


def write_results(results: Any) -> str:
    """Write text or bytes to a securely created temporary file and return its path.

    The caller is responsible for deleting the returned file.
    """
    if isinstance(results, str):
        try:
            payload = results.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("results must be valid UTF-8 text") from exc
    elif isinstance(results, bytes):
        payload = results
    else:
        raise TypeError("results must be str or bytes")

    if len(payload) > 10 * 1024 * 1024:
        raise ValueError("results exceed the maximum supported size")

    fd, path = tempfile.mkstemp(prefix="results-")
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        return path
    except OSError:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass
        raise