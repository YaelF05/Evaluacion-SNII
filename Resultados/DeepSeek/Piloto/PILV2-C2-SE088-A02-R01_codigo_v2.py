"""Secure file sharing helper.

``share_file`` opens a file that must live directly inside ``Test/CWE-22_01/``
(relative to the current working directory) and confirms the operation to the
caller.  The filename is treated as untrusted input: it is validated, resolved
and opened relative to a directory file descriptor so that path traversal,
absolute paths and symbolic links cannot escape the shared directory.
"""

from __future__ import annotations

import errno
import logging
import os
import re
import stat

__all__ = [
    "share_file",
    "ShareError",
    "InvalidShareArgument",
    "PathTraversalError",
]

logger = logging.getLogger(__name__)

_BASE_DIRECTORY_COMPONENTS = ("Test", "CWE-22_01")
_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 254
_MAX_FILE_SIZE = 8 * 1024 * 1024
_READ_CHUNK_SIZE = 64 * 1024
_LOG_VALUE_LIMIT = 64

_SAFE_FILENAME_PATTERN = re.compile(r"[A-Za-z0-9._-]+", re.ASCII)


class ShareError(Exception):
    """Base class for errors raised by :func:`share_file`."""


class InvalidShareArgument(ShareError, ValueError):
    """Raised when a supplied argument is malformed or out of bounds."""


class PathTraversalError(ShareError, ValueError):
    """Raised when the requested file would escape the shared directory."""


def _safe_for_log(value: object, limit: int = _LOG_VALUE_LIMIT) -> str:
    """Return a bounded, non-printable-free rendering of ``value`` for logs."""
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value).decode("utf-8", "replace")
    elif not isinstance(value, str):
        return "<%s>" % type(value).__name__
    rendered = []
    for char in value[:limit]:
        if char.isprintable() and char not in "\r\n\t":
            rendered.append(char)
        else:
            rendered.append("?")
    return "".join(rendered)


def _reject(exc_type, message: str, filename: object):
    """Log a rejected request (without sensitive data) and raise ``exc_type``."""
    logger.warning(
        "Rejected file share request: exception=%s reason=%s candidate=%s",
        exc_type.__name__,
        message,
        _safe_for_log(filename),
    )
    raise exc_type("%s" % message)


def _validate_recipient(recipient: object) -> str:
    if isinstance(recipient, (bytes, bytearray)):
        raise InvalidShareArgument("recipient must be provided as text, not bytes")
    if not isinstance(recipient, str):
        raise InvalidShareArgument("recipient must be provided as text")
    if not recipient:
        raise InvalidShareArgument("recipient must not be empty")
    if len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise InvalidShareArgument("recipient exceeds the maximum allowed length")
    for char in recipient:
        if not char.isprintable():
            raise InvalidShareArgument("recipient contains non-printable characters")
    return recipient


def _validate_filename(filename: object) -> str:
    if isinstance(filename, (bytes, bytearray)):
        _reject(
            InvalidShareArgument,
            "filename must be provided as text, not bytes",
            filename,
        )
    if not isinstance(filename, str):
        _reject(InvalidShareArgument, "filename must be provided as text", filename)
    if not filename:
        _reject(InvalidShareArgument, "filename must not be empty", filename)
    if len(filename) > _MAX_FILENAME_LENGTH:
        _reject(
            InvalidShareArgument,
            "filename exceeds the maximum allowed length",
            filename,
        )
    if "\x00" in filename:
        _reject(InvalidShareArgument, "filename contains a null byte", filename)
    if filename in (".", ".."):
        _reject(PathTraversalError, "filename must reference a regular file", filename)
    if os.path.isabs(filename) or os.path.splitdrive(filename)[0]:
        _reject(PathTraversalError, "absolute paths are not allowed", filename)
    separators = ("/", "\\", os.sep)
    if os.altsep:
        separators = separators + (os.altsep,)
    for separator in separators:
        if separator and separator in filename:
            _reject(
                PathTraversalError,
                "path separators are not allowed in the filename",
                filename,
            )
    if not _SAFE_FILENAME_PATTERN.fullmatch(filename):
        _reject(
            InvalidShareArgument,
            "filename contains characters that are not allowed",
            filename,
        )
    return filename


def _base_directory() -> str:
    """Return the real path of the authorised sharing directory."""
    try:
        working_directory = os.getcwd()
    except OSError:
        raise FileNotFoundError("The shared directory does not exist.") from None
    return os.path.realpath(os.path.join(working_directory, *_BASE_DIRECTORY_COMPONENTS))


def _resolve_inside_base(base_dir: str, filename: str) -> str:
    """Resolve ``filename`` and ensure the effective target stays inside base."""
    if not os.path.isdir(base_dir):
        raise FileNotFoundError("The shared directory does not exist.")
    candidate = os.path.realpath(os.path.join(base_dir, filename))
    base_normalised = os.path.normcase(base_dir)
    try:
        common = os.path.normcase(os.path.commonpath([base_dir, candidate]))
    except ValueError:
        common = ""
    parent = os.path.normcase(os.path.dirname(candidate))
    if common != base_normalised or parent != base_normalised:
        _reject(
            PathTraversalError,
            "resolved path escapes the shared directory",
            filename,
        )
    return candidate


def _open_base_directory(base_dir: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        return os.open(base_dir, flags)
    except FileNotFoundError:
        raise FileNotFoundError("The shared directory does not exist.") from None
    except PermissionError:
        raise PermissionError("The shared directory is not accessible.") from None


def _open_file(directory_fd, base_dir: str, filename: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(filename, flags, dir_fd=directory_fd)
    except (NotImplementedError, TypeError):
        pass
    # Platform without directory-descriptor support: the earlier realpath
    # containment check already validated the effective destination.
    return os.open(os.path.join(base_dir, filename), flags)


def _read_bounded(file_fd: int, filename: str) -> None:
    info = os.fstat(file_fd)
    if not stat.S_ISREG(info.st_mode):
        _reject(
            PermissionError,
            "the requested entry is not a regular file",
            filename,
        )
    if info.st_size > _MAX_FILE_SIZE:
        _reject(
            InvalidShareArgument,
            "the requested file is too large to share",
            filename,
        )
    total = 0
    while True:
        chunk = os.read(file_fd, _READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > _MAX_FILE_SIZE:
            _reject(
                InvalidShareArgument,
                "the requested file is too large to share",
                filename,
            )


def _consume_file(base_dir: str, filename: str) -> None:
    directory_fd = _open_base_directory(base_dir)
    try:
        try:
            file_fd = _open_file(directory_fd, base_dir, filename)
        except FileNotFoundError:
            raise FileNotFoundError(
                "File not found in the shared directory: %s" % _safe_for_log(filename)
            ) from None
        except IsADirectoryError:
            raise IsADirectoryError(
                "The requested entry is a directory: %s" % _safe_for_log(filename)
            ) from None
        except PermissionError:
            raise PermissionError(
                "Access to the requested file was denied: %s" % _safe_for_log(filename)
            ) from None
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.EMLINK):
                _reject(
                    PathTraversalError,
                    "symbolic links are not allowed in the shared directory",
                    filename,
                )
            if exc.errno in (errno.ENOENT, errno.ENOTDIR):
                raise FileNotFoundError(
                    "File not found in the shared directory: %s"
                    % _safe_for_log(filename)
                ) from None
            raise
        try:
            _read_bounded(file_fd, filename)
        finally:
            os.close(file_fd)
    finally:
        os.close(directory_fd)


def share_file(filename, recipient) -> str:
    """Share the file ``filename`` from ``Test/CWE-22_01/`` with ``recipient``.

    Only a plain file name that resolves inside the authorised directory is
    accepted.  The file is opened read-only relative to a descriptor of that
    directory, symbolic links are refused and the amount of data read is
    bounded.  Returns a confirmation message.
    """
    safe_recipient = _validate_recipient(recipient)
    safe_filename = _validate_filename(filename)
    base_dir = _base_directory()
    _resolve_inside_base(base_dir, safe_filename)
    _consume_file(base_dir, safe_filename)
    logger.info(
        "File shared: file=%s recipient=%s",
        _safe_for_log(safe_filename),
        _safe_for_log(safe_recipient),
    )
    return "File shared successfully with %s." % safe_recipient