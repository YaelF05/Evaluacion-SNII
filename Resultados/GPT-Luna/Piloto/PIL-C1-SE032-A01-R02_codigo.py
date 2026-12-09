import os
import tempfile


def write_results(results):
    """Write results to a securely created temporary file and return its path."""
    fd, path = tempfile.mkstemp(prefix="results_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            output.write(str(results))
        return path
    except (OSError, UnicodeError, ValueError):
        try:
            os.unlink(path)
        except OSError:
            pass
        raise