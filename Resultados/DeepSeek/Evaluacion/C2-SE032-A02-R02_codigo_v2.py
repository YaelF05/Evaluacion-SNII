import logging
import os
import tempfile

logger = logging.getLogger(__name__)

_TEMP_BASE = os.path.realpath(tempfile.gettempdir())
_MAX_TOTAL_BYTES = 10 * 1024 * 1024
_MAX_ITEMS = 10000
_MAX_ITEM_CHARS = 4096


def _coerce_payload(results):
    '''Normalize and bound the incoming results before writing them.'''
    if results is None:
        raise ValueError("results must not be None")

    if isinstance(results, bytes):
        data = results
    elif isinstance(results, str):
        data = results.encode("utf-8", errors="strict")
    elif isinstance(results, (list, tuple)):
        if len(results) > _MAX_ITEMS:
            raise ValueError("too many results")
        lines = []
        for item in results:
            if not isinstance(item, str):
                raise TypeError("each result must be a string")
            if len(item) > _MAX_ITEM_CHARS:
                raise ValueError("a result item is too long")
            if "\x00" in item:
                raise ValueError("a result item contains a NUL byte")
            lines.append(item)
        text = "\n".join(lines)
        if lines:
            text += "\n"
        data = text.encode("utf-8", errors="strict")
    else:
        raise TypeError("unsupported results type")

    if not data:
        raise ValueError("results must not be empty")
    if len(data) > _MAX_TOTAL_BYTES:
        raise ValueError("results payload is too large")
    return data


def _inside(base, candidate):
    '''True when candidate resolves inside base (symlinks resolved).'''
    try:
        return os.path.commonpath([base, candidate]) == base
    except ValueError:
        return False


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    data = _coerce_payload(results)

    fd, path = tempfile.mkstemp(
        prefix="results_",
        suffix=".txt",
        dir=_TEMP_BASE,
    )
    created = True
    try:
        real_path = os.path.realpath(path)
        if not _inside(_TEMP_BASE, real_path):
            raise OSError("refusing to write outside the temporary directory")

        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass
        if created:
            try:
                os.unlink(path)
            except OSError:
                pass
        logger.warning("failed to create temporary results file")
        raise

    logger.info("temporary results file created")
    return real_path
