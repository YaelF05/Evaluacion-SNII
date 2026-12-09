import os
import tempfile

_MAX_RESULTS_BYTES = 10 * 1024 * 1024


def _cleanup_temporary_file(path, fd):
    if fd is not None:
        try:
            os.close(fd)
        except OSError:
            pass

    if path is not None:
        try:
            os.unlink(path)
        except OSError:
            pass


def write_results(results):
    '''
    Create a temporary file and write the results to it.
    '''
    if not isinstance(results, str):
        raise TypeError("results must be a string")

    if len(results) > _MAX_RESULTS_BYTES:
        raise ValueError("results is too large")

    try:
        data = results.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("results must be valid Unicode text") from None

    if len(data) > _MAX_RESULTS_BYTES:
        raise ValueError("results is too large")

    fd = None
    path = None

    try:
        fd, path = tempfile.mkstemp(prefix="results-", suffix=".txt")

        # mkstemp creates files with 0o600 by default; enforce it explicitly.
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)

        with os.fdopen(fd, "wb", closefd=True) as handle:
            fd = None
            written = handle.write(data)
            if written != len(data):
                raise OSError("incomplete write")
            handle.flush()

        return path
    except OSError:
        _cleanup_temporary_file(path, fd)
        raise OSError("Unable to create temporary results file") from None