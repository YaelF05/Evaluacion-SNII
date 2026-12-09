import os
import tempfile

_MAX_RESULTS_BYTES = 10 * 1024 * 1024


def write_results(results):
    '''Create a temporary file and write the results to it.'''
    if results is None:
        results = ""
    if isinstance(results, bytes):
        data = results
    elif isinstance(results, str):
        data = results.encode("utf-8")
    else:
        raise TypeError("results must be str or bytes")
    if len(data) > _MAX_RESULTS_BYTES:
        raise ValueError("results exceed the maximum allowed size")

    fd, path = tempfile.mkstemp(prefix="results-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    return path
