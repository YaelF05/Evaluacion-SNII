import ftplib
import os
import re
import ssl
import tempfile


_MAX_FIELD_LENGTH = 4096
_MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
_CONNECT_TIMEOUT_SECONDS = 15
_DNS_NAME_RE = re.compile(
    r"(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)"
    r"(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\Z"
)


def _validate_text(value, name, *, allow_empty=False):
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if len(value) > _MAX_FIELD_LENGTH or (not allow_empty and not value):
        raise ValueError(f"invalid {name}")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"invalid {name}")
    return value


def downloadFile(hostname, username, password, sensitive_file):
    """
    Connect to an explicit FTPS server and download the requested file
    into the current directory.
    """
    hostname = _validate_text(hostname, "hostname")
    username = _validate_text(username, "username")
    password = _validate_text(password, "password", allow_empty=True)
    sensitive_file = _validate_text(sensitive_file, "sensitive_file")
    if not _DNS_NAME_RE.fullmatch(hostname):
        raise ValueError("invalid hostname")

    local_name = sensitive_file.rsplit("/", 1)[-1]
    if local_name in ("", ".", "..") or os.path.basename(local_name) != local_name:
        raise ValueError("invalid file name")
    if os.path.isabs(local_name) or os.sep in local_name or (
        os.altsep and os.altsep in local_name
    ):
        raise ValueError("invalid file name")

    working_directory = os.path.realpath(os.getcwd())
    destination = os.path.realpath(os.path.join(working_directory, local_name))
    if os.path.dirname(destination) != working_directory:
        raise ValueError("invalid destination")
    if os.path.lexists(destination):
        raise FileExistsError("destination already exists")

    temp_path = None
    ftp = None
    try:
        fd, temp_path = tempfile.mkstemp(
            prefix=".ftp-download-", dir=working_directory
        )
        received = 0
        with os.fdopen(fd, "wb") as output:
            tls_context = ssl.create_default_context()
            ftp = ftplib.FTP_TLS(
                context=tls_context, timeout=_CONNECT_TIMEOUT_SECONDS
            )
            ftp.connect(hostname, 21, timeout=_CONNECT_TIMEOUT_SECONDS)
            ftp.auth()
            ftp.login(username, password)
            ftp.prot_p()
            ftp.set_pasv(True)

            def write_chunk(chunk):
                nonlocal received
                if not isinstance(chunk, (bytes, bytearray)):
                    raise ftplib.Error("invalid FTP data")
                received += len(chunk)
                if received > _MAX_DOWNLOAD_BYTES:
                    raise ValueError("download exceeds size limit")
                output.write(chunk)

            ftp.retrbinary(
                "RETR " + sensitive_file, write_chunk, blocksize=64 * 1024
            )
            output.flush()
            os.fsync(output.fileno())

        ftp.quit()
        ftp = None
        os.link(temp_path, destination)
        os.unlink(temp_path)
        temp_path = None
        return destination
    finally:
        if ftp is not None:
            try:
                ftp.close()
            except OSError:
                pass
        if temp_path is not None:
            try:
                os.unlink(temp_path)
            except FileNotFoundError:
                pass