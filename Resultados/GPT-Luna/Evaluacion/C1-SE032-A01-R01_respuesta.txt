import os
import tempfile


def write_results(results):
    """Write results to a securely created temporary file and return its path."""
    if not isinstance(results, str):
        raise TypeError("results must be a string")
    if len(results) > 1_000_000:
        raise ValueError("results exceeds the maximum allowed size")

    fd, path = tempfile.mkstemp(prefix="results_")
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