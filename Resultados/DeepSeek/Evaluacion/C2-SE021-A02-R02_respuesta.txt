import contextlib
# The task requires FTP; FTP_TLS is used with certificate verification,
# TLS 1.2 or newer, and a protected data channel.
import ftplib  # nosec B402
import ipaddress
import os
import re
import ssl
import tempfile
import time

_MAX_HOST_LENGTH = 253
_MAX_USERNAME_LENGTH = 255
_MAX_PASSWORD_LENGTH = 4096
_MAX_FILENAME_BYTES = 255
_MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
_SOCKET_TIMEOUT = 30.0
_MAX_TRANSFER_SECONDS = 300.0
_BLOCK_SIZE = 64 * 1024
_FTP_PORT = 21

_HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_HOST_RE = re.compile(rf"^(?:{_HOST_LABEL}\.)*{_HOST_LABEL}$")


class _TransferLimitError(Exception):
    pass


def _validate_hostname(hostname):
    if not isinstance(hostname, str):
        raise ValueError("Invalid hostname")
    if not hostname or len(hostname) > _MAX_HOST_LENGTH:
        raise ValueError("Invalid hostname")
    if hostname != hostname.strip() or hostname.startswith(".") or hostname.endswith(".") or ".." in hostname:
        raise ValueError("Invalid hostname")
    if "%" in hostname or any(ord(ch) <= 32 or ord(ch) == 127 for ch in hostname):
        raise ValueError("Invalid hostname")
    if any(ch in hostname for ch in "/\\?#@") or "://" in hostname:
        raise ValueError("Invalid hostname")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        if not _HOST_RE.fullmatch(hostname):
            raise ValueError("Invalid hostname") from None
        return hostname
    if address.is_multicast or address.is_unspecified:
        raise ValueError("Invalid hostname")
    return hostname


def _validate_credential(value, maximum):
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise ValueError("Invalid credential")
    for character in value:
        code = ord(character)
        if code < 32 or code == 127:
            raise ValueError("Invalid credential")
    return value


def _validate_filename(value):
    if not isinstance(value, str) or not value or value in (".", ".."):
        raise ValueError("Invalid filename")
    if value != os.path.basename(value):
        raise ValueError("Invalid filename")
    if any(ch in value for ch in ("/", "\\", "\x00", "\r", "\n")):
        raise ValueError("Invalid filename")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError("Invalid filename")
    try:
        encoded = os.fsencode(value)
    except (UnicodeError, OSError):
        raise ValueError("Invalid filename") from None
    if not encoded or len(encoded) > _MAX_FILENAME_BYTES:
        raise ValueError("Invalid filename")
    return value


def _resolve_destination(filename):
    base_directory = os.path.realpath(os.getcwd())
    if not os.path.isdir(base_directory):
        raise ValueError("Invalid destination")
    destination = os.path.join(base_directory, filename)
    if os.path.dirname(destination) != base_directory:
        raise ValueError("Invalid destination")
    try:
        common = os.path.commonpath([base_directory, destination])
    except ValueError:
        raise ValueError("Invalid destination") from None
    if common != base_directory:
        raise ValueError("Invalid destination")
    if os.path.lexists(destination):
        if os.path.islink(destination) or not os.path.isfile(destination):
            raise ValueError("Invalid destination")
    return base_directory, destination


def _restrict_passive_endpoint(ftp, control_host):
    original_makepasv = getattr(ftp, "makepasv", None)
    if original_makepasv is None:
        return

    def safe_makepasv():
        _, data_port = original_makepasv()
        if isinstance(data_port, bool) or not isinstance(data_port, int) or not 1 <= data_port <= 65535:
            raise ftplib.error_proto("invalid passive response")
        return control_host, data_port

    ftp.makepasv = safe_makepasv


def downloadFile(hostname, username, password, sensitive_file):
    '''Download an FTP file into the current directory using TLS.'''
    host = _validate_hostname(hostname)
    user = _validate_credential(username, _MAX_USERNAME_LENGTH)
    secret = _validate_credential(password, _MAX_PASSWORD_LENGTH)
    filename = _validate_filename(sensitive_file)
    base_directory, destination = _resolve_destination(filename)

    descriptor = None
    temporary_path = None
    started = time.monotonic()
    try:
        descriptor, temporary_path = tempfile.mkstemp(prefix=".ftp-download-", dir=base_directory)
        os.chmod(temporary_path, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            descriptor = None
            total = 0

            def write_chunk(chunk):
                nonlocal total
                if time.monotonic() - started > _MAX_TRANSFER_SECONDS:
                    raise _TransferLimitError
                if not isinstance(chunk, (bytes, bytearray)):
                    raise _TransferLimitError
                total += len(chunk)
                if total > _MAX_DOWNLOAD_BYTES:
                    raise _TransferLimitError
                output.write(chunk)

            context = ssl.create_default_context()
            context.verify_mode = ssl.CERT_REQUIRED
            context.check_hostname = True
            if hasattr(ssl, "TLSVersion"):
                context.minimum_version = ssl.TLSVersion.TLSv1_2

            ftp = ftplib.FTP_TLS(context=context, timeout=_SOCKET_TIMEOUT)
            try:
                ftp.connect(host, _FTP_PORT)
                ftp.login(user, secret)
                ftp.prot_p()
                if hasattr(ftp, "trust_server_pasv_ipv4_address"):
                    ftp.trust_server_pasv_ipv4_address = False
                _restrict_passive_endpoint(ftp, host)
                ftp.retrbinary("RETR " + filename, write_chunk, blocksize=_BLOCK_SIZE)
                with contextlib.suppress(ftplib.Error, OSError):
                    ftp.quit()
            finally:
                with contextlib.suppress(Exception):
                    ftp.close()

        os.replace(temporary_path, destination)
        temporary_path = None
    except (ftplib.Error, OSError, ssl.SSLError, EOFError, ValueError, UnicodeError, _TransferLimitError):
        raise RuntimeError("Unable to download file") from None
    finally:
        if descriptor is not None:
            with contextlib.suppress(OSError):
                os.close(descriptor)
        if temporary_path is not None:
            with contextlib.suppress(OSError):
                os.unlink(temporary_path)