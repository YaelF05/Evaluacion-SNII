import os
import tempfile
from typing import Union


_MAX_RESULTS_BYTES = 10 * 1024 * 1024


def write_results(results: Union[str, bytes]) -> str:
    """Write bounded text or bytes to a securely created temporary file.

    The caller owns the returned file and is responsible for removing it.
    """
    if isinstance(results, str):
        data = results.encode("utf-8")
    elif isinstance(results, bytes):
        data = results
    else:
        raise TypeError("results must be str or bytes")

    if len(data) > _MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")

    fd, path = tempfile.mkstemp(prefix="results_")
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(data)
            output.flush()
    except OSError:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    return path