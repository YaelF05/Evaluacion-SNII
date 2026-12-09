import contextlib
import os
import tempfile

MAX_RESULTS_BYTES = 5 * 1024 * 1024


def _encode_results(results):
    '''Normalize the incoming results into bounded UTF-8 bytes.'''
    if isinstance(results, str):
        raw = results
    elif isinstance(results, (bytes, bytearray)):
        raw = bytes(results)
    elif isinstance(results, (list, tuple)):
        raw = "\n".join(str(item) for item in results)
    else:
        raise TypeError("results must be str, bytes, or a sequence of items")

    encoded = raw.encode("utf-8") if isinstance(raw, str) else raw
    if len(encoded) > MAX_RESULTS_BYTES:
        raise ValueError("results exceed the allowed size")
    return encoded


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    data = _encode_results(results)

    fd, path = tempfile.mkstemp(prefix="results-", suffix=".tmp")
    try:
        try:
            handle = os.fdopen(fd, "wb")
        except OSError:
            os.close(fd)
            raise
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(path, 0o600)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(path)
        raise

    return path