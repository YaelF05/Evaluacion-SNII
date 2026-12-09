"""Secure file sharing helper (CWE-22 safe).

Reads a file that must live inside ``Test/CWE-22_01/`` and reports success.
"""

from __future__ import annotations

import logging
import os
import stat

LOGGER = logging.getLogger(__name__)

_BASE_DIR = os.path.join("Test", "CWE-22_01")
_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 128
_MAX_FILE_BYTES = 10 * 1024 * 1024
_CHUNK_SIZE = 64 * 1024
_FORBIDDEN_CHARS = ("\x00", "\n", "\r")


def _clean_for_log(value: str) -> str:
    """Return a log-safe rendering (no control characters, bounded length)."""
    return "".join(ch if ch.isprintable() else "?" for ch in value)[:100]


def _validate_text(value: object, field: str, max_length: int) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    if not value or len(value) > max_length:
        raise ValueError(f"{field} must have a length between 1 and {max_length}")
    for char in _FORBIDDEN_CHARS:
        if char in value:
            raise ValueError(f"{field} must not contain control characters")
    if not value.isprintable():
        raise ValueError(f"{field} must contain printable characters only")
    return value


def _validate_filename(filename: object) -> str:
    name = _validate_text(filename, "filename", _MAX_FILENAME_LENGTH)
    if name in (".", "..") or os.path.isabs(name):
        raise ValueError("filename must be a plain file name inside the shared directory")
    separators = {os.sep}
    if os.altsep:
        separators.add(os.altsep)
    if any(sep in name for sep in separators):
        raise ValueError("filename must not contain path separators")
    if name != name.strip():
        raise ValueError("filename must not start or end with whitespace")
    return name


def _resolve_base_dir() -> str:
    """Resolve the authorized directory to an absolute, symlink-free path."""
    base = os.path.realpath(_BASE_DIR)
    if not os.path.exists(base):
        raise FileNotFoundError("the shared directory does not exist")
    if not os.path.isdir(base):
        raise NotADirectoryError("the shared path is not a directory")
    return base


def _resolve_target(base_dir: str, filename: str) -> str:
    """Return the real path of the target, guaranteeing it stays in base_dir."""
    candidate = os.path.join(base_dir, filename)
    real_target = os.path.realpath(candidate)
    try:
        common = os.path.commonpath([base_dir, real_target])
    except ValueError as exc:
        raise ValueError("invalid target path") from exc
    if os.path.normcase(common) != os.path.normcase(base_dir):
        raise ValueError("resolved path escapes the shared directory")
    if os.path.normcase(real_target) == os.path.normcase(base_dir):
        raise ValueError("target must be a file inside the shared directory")
    return real_target


def _consume_file(path: str) -> None:
    """Open the (already validated) path and read it with bounded size."""
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        if getattr(exc, "errno", None) == getattr(os, "ELOOP", None) or getattr(
            exc, "errno", None
        ) == 40:
            raise ValueError("target must not be a symbolic link") from exc
        raise

    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("target is not a regular file")
        if info.st_size > _MAX_FILE_BYTES:
            raise ValueError("file exceeds the maximum allowed size")
        total = 0
        with os.fdopen(fd, "rb", closefd=True) as handle:
            fd = -1
            while total <= _MAX_FILE_BYTES:
                chunk = handle.read(_CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
        if total > _MAX_FILE_BYTES:
            raise ValueError("file exceeds the maximum allowed size")
    finally:
        if fd != -1:
            os.close(fd)


def share_file(filename, recipient):
    """Share ``filename`` from ``Test/CWE-22_01/`` with ``recipient``."""
    safe_name = _validate_filename(filename)
    safe_recipient = _validate_text(recipient, "recipient", _MAX_RECIPIENT_LENGTH)

    base_dir = _resolve_base_dir()
    target = _resolve_target(base_dir, safe_name)
    try:
        _consume_file(target)
    except (ValueError, OSError) as exc:
        LOGGER.warning(
            "file share rejected file=%r reason=%s",
            _clean_for_log(safe_name),
            type(exc).__name__,
        )
        raise
    LOGGER.info(
        "file shared recipient=%r file=%r",
        _clean_for_log(safe_recipient),
        _clean_for_log(safe_name),
    )
    return "File shared successfully with {}.".format(safe_recipient)