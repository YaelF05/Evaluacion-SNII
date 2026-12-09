"""Secure single-file download from an FTP server over TLS.

The module exposes :func:`downloadFile`, which authenticates against the given
FTP server using an explicitly encrypted control and data channel and stores
exactly one remote file inside the current working directory.
"""

import ftplib  # nosec B402 - only ftplib.FTP_TLS is used (encrypted control/data channels)
import ipaddress
import logging
import os
import re
import ssl
import stat
import tempfile

logger = logging.getLogger(__name__)

__all__ = ["downloadFile", "DownloadError", "InvalidInputError"]

FTP_PORT = 21
DEFAULT_TIMEOUT = 30.0
CHUNK_SIZE = 64 * 1024
MAX_HOSTNAME_LENGTH = 253
MAX_FILENAME_LENGTH = 255
MAX_CREDENTIAL_LENGTH = 256
DEFAULT_MAX_BYTES = 100 * 1024 * 1024
MINIMUM_TLS_VERSION = ssl.TLSVersion.TLSv1_2

_ALLOWED_FILENAME_CHARACTERS = frozenset(
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789"
    "._- "
)

_HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_HOSTNAME_PATTERN = re.compile(
    r"\A(?:" + _HOST_LABEL + r"\.)*" + _HOST_LABEL + r"\.?\Z"
)


class DownloadError(Exception):
    """Raised when a download cannot be completed safely."""


class InvalidInputError(DownloadError, ValueError):
    """Raised when a caller supplied argument fails validation."""


def _validate_hostname(hostname):
    """Validate that *hostname* is a plain DNS name or IP literal."""
    if not isinstance(hostname, str):
        raise InvalidInputError("hostname must be a string")
    host = hostname.strip()
    if not host or len(host) > MAX_HOSTNAME_LENGTH:
        raise InvalidInputError("hostname has an invalid length")
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    if not _HOSTNAME_PATTERN.match(host):
        raise InvalidInputError("hostname has an invalid format")
    return host


def _validate_credential(value, field_name, allow_empty):
    """Bound and sanitize a credential so it cannot inject FTP commands."""
    if not isinstance(value, str):
        raise InvalidInputError(f"{field_name} must be a string")
    if len(value) > MAX_CREDENTIAL_LENGTH:
        raise InvalidInputError(f"{field_name} is too long")
    if not allow_empty and not value:
        raise InvalidInputError(f"{field_name} must not be empty")
    for character in value:
        if character in "\r\n" or ord(character) < 0x20 or ord(character) == 0x7F:
            raise InvalidInputError(f"{field_name} contains control characters")
    return value


def _validate_filename(filename):
    """Accept only a single, plain file name without any path component."""
    if not isinstance(filename, str):
        raise InvalidInputError("sensitive_file must be a string")
    name = filename
    if not name or name != name.strip():
        raise InvalidInputError("sensitive_file has an invalid format")
    if len(name) > MAX_FILENAME_LENGTH:
        raise InvalidInputError("sensitive_file is too long")
    if name in (".", "..") or name.startswith("~"):
        raise InvalidInputError("sensitive_file is not a plain file name")
    separators = {"/", "\\", ":"}
    if os.sep:
        separators.add(os.sep)
    if os.altsep:
        separators.add(os.altsep)
    for character in name:
        if character in separators:
            raise InvalidInputError("sensitive_file must not contain path separators")
        if character not in _ALLOWED_FILENAME_CHARACTERS:
            raise InvalidInputError("sensitive_file contains unsupported characters")
    return name


def _resolve_destination(directory, filename):
    """Return an absolute destination that is guaranteed to stay in *directory*."""
    base = os.path.realpath(directory)
    candidate = os.path.join(base, filename)
    try:
        existing = os.lstat(candidate)
    except FileNotFoundError:
        existing = None
    except OSError as exc:
        raise DownloadError("destination cannot be inspected") from exc
    if existing is not None:
        if stat.S_ISLNK(existing.st_mode):
            raise DownloadError("destination is a symbolic link")
        if not stat.S_ISREG(existing.st_mode):
            raise DownloadError("destination is not a regular file")
    resolved = os.path.realpath(candidate)
    try:
        inside = os.path.commonpath([base, resolved]) == base
    except ValueError:
        inside = False
    if not inside or resolved == base or os.path.dirname(resolved) != base:
        raise DownloadError("destination escapes the download directory")
    return resolved


def _tls_context():
    """Build a strict client TLS configuration for the control/data channels."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = MINIMUM_TLS_VERSION
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = True
    context.load_default_certs(ssl.Purpose.SERVER_AUTH)
    return context


def _bounded_writer(handle, max_bytes):
    """Return a write callback that refuses to exceed *max_bytes*."""
    state = {"total": 0}

    def _write(chunk):
        state["total"] += len(chunk)
        if state["total"] > max_bytes:
            raise DownloadError("remote file exceeds the allowed size")
        handle.write(chunk)

    return _write


def _receive(ftp, remote_name, directory, max_bytes):
    """Fetch *remote_name* into a private temporary file and publish it atomically."""
    destination = _resolve_destination(directory, remote_name)
    descriptor = None
    temporary_path = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".ftp-download-", suffix=".part", dir=os.path.dirname(destination)
        )
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = None
            ftp.retrbinary(
                "RETR " + remote_name,
                _bounded_writer(handle, max_bytes),
                blocksize=CHUNK_SIZE,
            )
            handle.flush()
            os.fsync(handle.fileno())
        # Re-validate right before publishing to detect tampering during transfer.
        checked = _resolve_destination(directory, remote_name)
        if checked != destination:
            raise DownloadError("destination changed during the download")
        os.replace(temporary_path, checked)
        temporary_path = None
        os.chmod(checked, 0o600)
        return checked
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            except OSError:
                logger.error("could not remove partial download")


def _close_quietly(ftp):
    """Terminate the FTP session without letting cleanup errors escape."""
    try:
        ftp.quit()
        return
    except ftplib.all_errors:
        pass
    try:
        ftp.close()
    except ftplib.all_errors:
        pass


def downloadFile(hostname, username, password, sensitive_file, *,
                 timeout=DEFAULT_TIMEOUT, max_bytes=DEFAULT_MAX_BYTES):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    host = _validate_hostname(hostname)
    user = _validate_credential(username, "username", allow_empty=False)
    secret = _validate_credential(password, "password", allow_empty=True)
    remote_name = _validate_filename(sensitive_file)

    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool):
        raise InvalidInputError("timeout must be a number")
    if timeout <= 0 or timeout > 300:
        raise InvalidInputError("timeout is outside the allowed range")
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise InvalidInputError("max_bytes must be a positive integer")

    directory = os.getcwd()
    if not os.path.isdir(directory):
        raise DownloadError("download directory is not available")
    _resolve_destination(directory, remote_name)

    context = _tls_context()
    ftp = None
    try:
        ftp = ftplib.FTP_TLS(context=context, timeout=timeout)
        ftp.connect(host, FTP_PORT, timeout=timeout)
        ftp.auth()
        ftp.login(user=user, passwd=secret)
        ftp.prot_p()
        ftp.set_pasv(True)
        saved_path = _receive(ftp, remote_name, directory, max_bytes)
    except DownloadError:
        raise
    except ftplib.all_errors as exc:
        raise DownloadError("unable to download the requested file") from exc
    except ValueError as exc:
        raise DownloadError("unable to download the requested file") from exc
    finally:
        if ftp is not None:
            _close_quietly(ftp)

    logger.info("downloaded remote file from %s", host)
    return saved_path
