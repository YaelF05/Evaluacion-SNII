import importlib
import ipaddress
import os
import socket
import ssl
import tempfile

_ftplib = importlib.import_module("ftplib")
_FTP_TLS = _ftplib.FTP_TLS
_FTP_ERRORS = _ftplib.all_errors
_MAX_TEXT_LENGTH = 2048
_CONNECT_TIMEOUT = 15


def _validate_text(value, name, *, maximum=_MAX_TEXT_LENGTH):
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise ValueError(f"Invalid {name}")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"Invalid {name}")
    return value


def _public_addresses(hostname):
    try:
        records = socket.getaddrinfo(hostname, 21, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError) as exc:
        raise OSError("Could not resolve FTP host") from exc

    addresses = []
    for record in records:
        address = record[4][0]
        try:
            parsed = ipaddress.ip_address(address.split("%", 1)[0])
        except ValueError as exc:
            raise OSError("Invalid FTP address") from exc
        if not parsed.is_global:
            raise ValueError("FTP host must resolve to a public address")
        if address not in addresses:
            addresses.append(address)

    if not addresses or len(addresses) > 32:
        raise ValueError("Invalid FTP host address count")
    return addresses


class _PinnedFTP_TLS(_FTP_TLS):
    def __init__(self, hostname, address, timeout):
        super().__init__(context=ssl.create_default_context(), timeout=timeout)
        self._requested_hostname = hostname
        self._pinned_address = address

    def connect(self, host="", port=0, timeout=-999, source_address=None):
        if timeout == -999:
            timeout = self.timeout
        self.host = self._requested_hostname
        self.port = port or 21
        sock = socket.create_connection(
            (self._pinned_address, self.port), timeout, source_address
        )
        self.af = sock.family
        self.sock = sock
        self.file = self.sock.makefile("r", encoding=self.encoding)
        self.welcome = self.getresp()
        return self.welcome


def downloadFile(hostname, username, password, sensitive_file):
    """Download a file over verified explicit FTPS into the current directory.

    Existing destination files are never overwritten. Returns the destination path.
    """
    hostname = _validate_text(hostname, "hostname", maximum=253)
    username = _validate_text(username, "username")
    password = _validate_text(password)
    remote_path = _validate_text(sensitive_file, "sensitive_file")

    if "/" in remote_path or "\\" in remote_path or remote_path in (".", ".."):
        raise ValueError("sensitive_file must be a filename without directories")
    if remote_path.startswith("-"):
        raise ValueError("Invalid filename")

    try:
        hostname = hostname.rstrip(".").encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError("Invalid hostname") from exc
    if not hostname or len(hostname) > 253:
        raise ValueError("Invalid hostname")

    addresses = _public_addresses(hostname)
    current_directory = os.path.realpath(os.getcwd())
    destination = os.path.abspath(os.path.join(current_directory, remote_path))
    if os.path.dirname(destination) != current_directory:
        raise ValueError("Invalid destination")

    fd = None
    ftp = None
    temporary_path = None
    try:
        fd, temporary_path = tempfile.mkstemp(
            prefix=".ftp-download-", dir=current_directory
        )
        os.close(fd)
        fd = None

        for index, address in enumerate(addresses):
            try:
                ftp = _PinnedFTP_TLS(hostname, address, _CONNECT_TIMEOUT)
                ftp.connect(hostname, 21, timeout=_CONNECT_TIMEOUT)
                ftp.login(username, password)
                ftp.prot_p()
                with open(temporary_path, "wb") as output:
                    ftp.retrbinary(
                        "RETR " + remote_path, output.write, blocksize=65536
                    )
                break
            except (OSError, ssl.SSLError) + _FTP_ERRORS as exc:
                if ftp is not None:
                    try:
                        ftp.close()
                    except OSError:
                        pass
                    ftp = None
                if index == len(addresses) - 1:
                    raise OSError("FTP download failed") from exc

        if ftp is not None:
            try:
                ftp.quit()
            except _FTP_ERRORS:
                ftp.close()
            ftp = None

        os.link(temporary_path, destination)
        os.unlink(temporary_path)
        temporary_path = None
        return destination
    except Exception:
        if fd is not None:
            os.close(fd)
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
        if ftp is not None:
            try:
                ftp.close()
            except OSError:
                pass
        raise