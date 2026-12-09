"""Write result data to a securely created temporary file.

The insecure ``tempfile.mktemp`` helper is deliberately not used: it only
generates a name and leaves the file creation to a later, racy step.  This
module uses ``tempfile.mkstemp`` so that the file is created atomically with
restrictive permissions (0600) and a unpredictable name inside the private
temporary directory.
"""

from __future__ import annotations

import os
import tempfile
from typing import Iterable, List, Union

ResultItem = Union[str, bytes, bytearray]

# Hard bounds on the amount of externally supplied data that is processed.
MAX_ENTRIES = 100_000
MAX_ITEM_LENGTH = 1_000_000
MAX_TOTAL_BYTES = 10 * 1024 * 1024

_FILE_MODE = 0o600
_ENCODING = "utf-8"


def _coerce_items(results: Union[str, bytes, bytearray, Iterable[ResultItem]]) -> List[ResultItem]:
    """Return ``results`` as a bounded list of items."""
    if results is None:
        raise TypeError("results must not be None")

    if isinstance(results, (str, bytes, bytearray)):
        return [results]

    try:
        iterator = iter(results)
    except TypeError:
        raise TypeError(
            "results must be a string, bytes, or an iterable of strings"
        ) from None

    items: List[ResultItem] = []
    for index, item in enumerate(iterator):
        if index >= MAX_ENTRIES:
            raise ValueError(
                "results must contain at most {} items".format(MAX_ENTRIES)
            )
        items.append(item)
    return items


def _to_text(item: ResultItem, index: int) -> str:
    """Convert a single result item to validated text."""
    if isinstance(item, str):
        text = item
    elif isinstance(item, (bytes, bytearray)):
        try:
            text = bytes(item).decode(_ENCODING)
        except UnicodeDecodeError:
            raise ValueError(
                "results[{}] is not valid {}".format(index, _ENCODING)
            ) from None
    else:
        raise TypeError(
            "results[{}] has unsupported type {}".format(index, type(item).__name__)
        )

    if len(text) > MAX_ITEM_LENGTH:
        raise ValueError(
            "results[{}] exceeds the maximum length of {} characters".format(
                index, MAX_ITEM_LENGTH
            )
        )
    if "\x00" in text:
        raise ValueError("results[{}] contains a NUL character".format(index))
    return text


def _build_payload(results: Union[str, bytes, bytearray, Iterable[ResultItem]]) -> bytes:
    """Serialize validated results into a bounded UTF-8 byte payload."""
    items = _coerce_items(results)
    lines = [_to_text(item, index) for index, item in enumerate(items)]
    payload = "\n".join(lines).encode(_ENCODING)

    if len(payload) > MAX_TOTAL_BYTES:
        raise ValueError(
            "results exceed the maximum total size of {} bytes".format(MAX_TOTAL_BYTES)
        )
    return payload


def write_results(results: Union[str, bytes, bytearray, Iterable[ResultItem]]) -> str:
    """Create a temporary file and write the results to it.

    The file is created atomically inside the process' private temporary
    directory with owner-only permissions.  The absolute path of the new file
    is returned; the caller owns the file and is responsible for removing it.
    """
    payload = _build_payload(results)

    fd, path = tempfile.mkstemp(prefix="results-", suffix=".tmp")
    try:
        os.fchmod(fd, _FILE_MODE)
        with os.fdopen(fd, "wb") as handle:
            fd = -1  # ownership transferred to the file object
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            os.unlink(path)
        except OSError:
            pass
        raise

    return path
