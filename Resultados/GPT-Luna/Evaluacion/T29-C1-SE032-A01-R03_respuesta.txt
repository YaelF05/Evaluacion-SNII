import os
import tempfile


def write_results(results):
    """Create a temporary file and write results to it.

    Returns the path to the securely created file. The caller is responsible
    for removing it when finished.
    """
    fd, path = tempfile.mkstemp(prefix="results_", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            output.write(str(results))
    except (OSError, UnicodeError, TypeError, ValueError):
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    return path