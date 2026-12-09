"""Write computation results to a securely created temporary file."""

from __future__ import annotations

import os
import tempfile
from typing import Iterable

# Bounds that keep a hostile or buggy iterable from exhausting memory or disk.
MAX_ENTRIES = 100_000
MAX_ENTRY_CHARS = 1_000_000
MAX_TOTAL_BYTES = 64 * 1024 * 1024

_FILE_MODE = 0o600
_ENCODING = "utf-8"


def _entry_to_text(item: object) -> str:
    """Validate one result entry and convert it to text."""
    if isinstance(item, str):
        text = item
    elif isinstance(item, bool):
        text = "True" if item else "False"
    elif isinstance(item, int):
        text = str(item)
    elif isinstance(item, float):
        text = repr(item)
    else:
        raise TypeError(
            "results entries must be str, int, float or bool, got "
            f"{type(item).__name__}"
        )

    if len(text) > MAX_ENTRY_CHARS:
        raise ValueError(
            f"results entry exceeds the maximum length of {MAX_ENTRY_CHARS}"
        )
    if "\x00" in text:
        raise ValueError("results entries must not contain NUL characters")
    return text


def write_results(results: Iterable[object]) -> str:
    """Write ``results`` to a new temporary file and return its path.

    The file is created atomically with owner-only permissions (0600) in the
    platform temporary directory. Each entry is written on its own line. If any
    entry is invalid or the write fails, the partial file is removed and the
    error is propagated.
    """
    if results is None:
        raise TypeError("results must be an iterable of entries")
    if isinstance(results, (str, bytes, bytearray)):
        raise TypeError("results must be an iterable of entries, not a string")
    if not hasattr(results, "__iter__"):
        raise TypeError("results must be an iterable of entries")

    # mkstemp creates the file with O_CREAT | O_EXCL and mode 0600, so the
    # destination cannot be pre-created or replaced by a symbolic link.
    fd, path = tempfile.mkstemp(prefix="results-", suffix=".txt")

    try:
        os.fchmod(fd, _FILE_MODE)

        with os.fdopen(
            fd, "w", encoding=_ENCODING, errors="strict", newline="\n"
        ) as handle:
            fd = -1  # ownership transferred to ``handle``

            total_bytes = 0
            count = 0

            for item in results:
                count += 1
                if count > MAX_ENTRIES:
                    raise ValueError(
                        f"results exceeds the maximum of {MAX_ENTRIES} entries"
                    )

                text = _entry_to_text(item)
                line = text + "\n"
                line_bytes = len(line.encode(_ENCODING))

                total_bytes += line_bytes
                if total_bytes > MAX_TOTAL_BYTES:
                    raise ValueError(
                        "results exceed the maximum total size of "
                        f"{MAX_TOTAL_BYTES} bytes"
                    )

                handle.write(line)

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
