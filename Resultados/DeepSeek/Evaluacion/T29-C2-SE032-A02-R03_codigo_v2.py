import os
import tempfile

MAX_RESULTS = 10000
MAX_OUTPUT_BYTES = 4 * 1024 * 1024
TEMP_PREFIX = "results_"
TEMP_SUFFIX = ".txt"
FILE_MODE = 0o600


def _is_inside(base_dir, path):
    '''Return True when the resolved path stays inside the resolved base dir.'''
    base_real = os.path.realpath(base_dir)
    path_real = os.path.realpath(path)
    try:
        return os.path.commonpath([base_real, path_real]) == base_real
    except ValueError:
        return False


def _to_text(item):
    '''Convert a single result value into a bounded, safe text line.'''
    if isinstance(item, str):
        text = item
    elif isinstance(item, (bytes, bytearray)):
        text = bytes(item).decode("utf-8", "replace")
    elif isinstance(item, (int, float, bool)):
        text = repr(item)
    elif item is None:
        text = "None"
    else:
        raise TypeError(
            "unsupported result type: {0}".format(type(item).__name__)
        )
    if "\x00" in text:
        raise ValueError("results must not contain NUL characters")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.endswith("\n"):
        text = text[:-1]
    return text


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    if isinstance(results, (str, bytes, bytearray)):
        raise TypeError(
            "results must be an iterable of values, not a single string"
        )
    try:
        iterator = iter(results)
    except TypeError:
        raise TypeError("results must be an iterable of values") from None

    base_dir = tempfile.gettempdir()
    fd, path = tempfile.mkstemp(
        prefix=TEMP_PREFIX, suffix=TEMP_SUFFIX, dir=base_dir
    )

    try:
        if not _is_inside(base_dir, path):
            raise OSError("temporary file was created outside the temp directory")

        try:
            os.chmod(path, FILE_MODE)
        except OSError:
            os.close(fd)
            raise

        try:
            handle = os.fdopen(fd, "w", encoding="utf-8", newline="\n")
        except BaseException:
            os.close(fd)
            raise

        written = 0
        count = 0
        with handle:
            for item in iterator:
                count += 1
                if count > MAX_RESULTS:
                    raise ValueError("too many results to write")
                line = _to_text(item) + "\n"
                written += len(line.encode("utf-8"))
                if written > MAX_OUTPUT_BYTES:
                    raise ValueError("results exceed the maximum output size")
                handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            os.unlink(path)
        except OSError:
            pass
        raise

    return path
