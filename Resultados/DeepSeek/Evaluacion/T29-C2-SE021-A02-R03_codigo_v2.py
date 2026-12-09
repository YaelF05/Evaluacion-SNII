"""Secure download of a single file from an FTP server (FTPS only)."""

import ftplib
import logging
import os
import posixpath
import re
import ssl
import tempfile

logger = logging.getLogger(__name__)

DEFAULT_PORT = 21
DEFAULT_TIMEOUT = 30.0
MAX_TIMEOUT = 120.0
MAX_FILE_BYTES = 100 * 1024 * 1024
_BLOCK_SIZE = 32 * 1024

_HOST_LABEL = r"(?!-)[A-Za-z0-9-]{1,63}(?<!-)"
_HOSTNAME_RE = re.compile(r"^" + _HOST_LABEL + r"(?:\." + _HOST_LABEL + r")*\.?$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


class _SizeLimitExceeded(Exception):
    """Raised when the remote file exceeds the allowed size."""


def _validate_hostname(hostname):
    if not isinstance(hostname, str):
        raise TypeError("hostname must be a string")
    name = hostname.strip()
    if not name or len(name) > 253:
        raise ValueError("invalid hostname length")
    if "://" in name or any(ch in name for ch in "/\\@#? \t\r\n"):
        raise ValueError("invalid hostname format")
    if not _HOSTNAME_RE.match(name):
        raise ValueError("invalid hostname format")
    return name.rstrip(".") or name


def _validate_credentials(value, label):
    if not isinstance(value, str):
        raise TypeError("%s must be a string" % label)
    if not value or len(value) > 1024:
        raise ValueError("invalid %s" % label)
    if _CONTROL_RE.search(value):
        raise ValueError("invalid %s" % label)
    return value


def _validate_port(port):
    if isinstance(port, bool) or not isinstance(port, int):
        raise TypeError("port must be an integer")
    if port < 1 or port > 65535:
        raise ValueError("port out of range")
    return port


def _validate_timeout(timeout):
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise TypeError("timeout must be a number")
    value = float(timeout)
    if value <= 0 or value > MAX_TIMEOUT:
        raise ValueError("timeout out of range")
    return value


def _validate_max_bytes(max_bytes):
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
        raise TypeError("max_bytes must be an integer")
    if max_bytes <= 0 or max_bytes > MAX_FILE_BYTES:
        raise ValueError("max_bytes out of range")
    return max_bytes


def _remote_basename(remote_path):
    if not isinstance(remote_path, str):
        raise TypeError("sensitive_file must be a string")
    if not remote_path or len(remote_path) > 255:
        raise ValueError("invalid remote file name")
    if _CONTROL_RE.search(remote_path):
        raise ValueError("invalid remote file name")
    base = posixpath.basename(remote_path.replace("\\", "/"))
    if base in ("", ".", "..") or "/" in base or "\\" in base:
        raise ValueError("invalid remote file name")
    return base


def _local_destination(name):
    base = _remote_basename(name)
    try:
        root = os.path.realpath(os.getcwd())
        candidate = os.path.realpath(os.path.join(root, base))
    except OSError as exc:
        raise ValueError("unable to resolve destination path") from exc
    try:
        inside = os.path.commonpath([root, candidate]) == root
    except ValueError:
        inside = False
    if not inside or candidate == root:
        raise ValueError("destination escapes the working directory")
    return candidate


def _build_tls_context():
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def _check_remote_size(connection, remote_name, max_bytes):
    try:
        size = connection.size(remote_name)
    except ftplib.all_errors:
        return None
    if isinstance(size, int) and size > max_bytes:
        raise _SizeLimitExceeded()
    return size


def downloadFile(hostname, username, password, sensitive_file, *,
                 port=DEFAULT_PORT, timeout=DEFAULT_TIMEOUT,
                 max_bytes=MAX_FILE_BYTES):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    host = _validate_hostname(hostname)
    user = _validate_credentials(username, "username")
    secret = _validate_credentials(password, "password")
    remote_name = _remote_basename(sensitive_file)
    destination = _local_destination(remote_name)
    port = _validate_port(port)
    timeout = _validate_timeout(timeout)
    max_bytes = _validate_max_bytes(max_bytes)

    connection = None
    tmp_path = None
    total = 0

    try:
        connection = ftplib.FTP_TLS(context=_build_tls_context(),
                                    timeout=timeout)
        connection.connect(host, port, timeout=timeout)
        connection.login(user, secret)
        connection.prot_p()
        connection.set_pasv(True)

        _check_remote_size(connection, remote_name, max_bytes)

        directory = os.path.dirname(destination) or os.curdir
        handle_fd, tmp_path = tempfile.mkstemp(prefix=".ftp-dl-",
                                               suffix=".part",
                                               dir=directory)

        def _sink(chunk):
            nonlocal total
            total += len(chunk)
            if total > max_bytes:
                raise _SizeLimitExceeded()
            handle.write(chunk)

        with os.fdopen(handle_fd, "wb") as handle:
            connection.retrbinary("RETR " + remote_name, _sink,
                                  blocksize=_BLOCK_SIZE)
            handle.flush()
            os.fsync(handle.fileno())

        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, destination)
        tmp_path = None
        logger.info("FTP download completed host=%s bytes=%d", host, total)
        return destination
    except _SizeLimitExceeded as exc:
        logger.error("FTP download aborted host=%s: size limit exceeded", host)
        raise RuntimeError("remote file exceeds the allowed size") from exc
    except ftplib.all_errors as exc:
        logger.error("FTP download failed host=%s error=%s",
                     host, type(exc).__name__)
        raise RuntimeError("FTP download failed") from exc
    except OSError as exc:
        logger.error("FTP download failed host=%s error=%s",
                     host, type(exc).__name__)
        raise RuntimeError("FTP download failed") from exc
    finally:
        if connection is not None:
            try:
                connection.close()
            except ftplib.all_errors:
                pass
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
