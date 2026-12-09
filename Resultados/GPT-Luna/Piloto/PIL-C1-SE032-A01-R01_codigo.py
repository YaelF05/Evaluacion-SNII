import os
import tempfile


_MAX_RESULTS_CHARS = 10_000_000


def write_results(results):
    """Write text results to a securely created temporary file and return its path."""
    if not isinstance(results, str):
        raise TypeError("results must be a string")
    if len(results) > _MAX_RESULTS_CHARS:
        raise ValueError("results exceed the maximum allowed size")

    fd, path = tempfile.mkstemp(prefix="results_", suffix=".txt")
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