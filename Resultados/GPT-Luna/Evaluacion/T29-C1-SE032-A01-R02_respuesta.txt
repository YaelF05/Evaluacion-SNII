import os
import tempfile


def write_results(results):
    """Write text or bytes to a securely created temporary file and return its path."""
    if not isinstance(results, (str, bytes)):
        raise TypeError("results must be str or bytes")

    data = results.encode("utf-8") if isinstance(results, str) else results
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("results exceed the maximum allowed size")

    fd, path = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(data)
    except OSError:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise

    return path