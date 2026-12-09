import os
import tempfile
from typing import Union


def write_results(results: Union[str, bytes]) -> str:
    """Write results to a securely created temporary file and return its path."""
    if isinstance(results, str):
        data = results.encode("utf-8")
    elif isinstance(results, bytes):
        data = results
    else:
        raise TypeError("results must be str or bytes")

    if len(data) > 10 * 1024 * 1024:
        raise ValueError("results exceed the maximum allowed size")

    file_descriptor, path = tempfile.mkstemp(prefix="results-")
    try:
        with os.fdopen(file_descriptor, "wb") as temporary_file:
            file_descriptor = -1
            temporary_file.write(data)
            temporary_file.flush()
        return path
    except OSError:
        if file_descriptor >= 0:
            os.close(file_descriptor)
        try:
            os.unlink(path)
        except OSError:
            pass
        raise