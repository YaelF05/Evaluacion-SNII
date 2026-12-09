import os
import tempfile


def write_results(results):
    """Write text results to a securely created temporary file and return its path."""
    if not isinstance(results, str):
        raise TypeError("results must be a string")
    if len(results) > 10_000_000:
        raise ValueError("results is too large")

    fd, path = tempfile.mkstemp(prefix="results-", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as output:
            output.write(results)
    except BaseException:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    return path