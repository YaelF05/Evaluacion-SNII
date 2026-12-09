import os
import tempfile


def write_results(results):
    """Write bounded text results to a securely created temporary file.

    Returns the file path; the caller is responsible for removing the file.
    """
    if not isinstance(results, str):
        raise TypeError("results must be text")
    if len(results) > 1_000_000:
        raise ValueError("results are too large")

    file_descriptor, file_path = tempfile.mkstemp(prefix="results_")
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="") as output:
            output.write(results)
    except (OSError, UnicodeError):
        try:
            os.close(file_descriptor)
        except OSError:
            pass
        try:
            os.unlink(file_path)
        except OSError:
            pass
        raise
    return file_path