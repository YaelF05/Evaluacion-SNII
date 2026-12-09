import ftplib
import os
import re
import socket


def downloadFile(hostname, username, password, sensitive_file):
    """Download one file from an FTP server into the current directory."""
    max_text_length = 255
    max_file_length = 255
    timeout_seconds = 15

    if not isinstance(hostname, str) or not hostname or len(hostname) > max_text_length:
        raise ValueError("Invalid hostname")
    if not isinstance(username, str) or len(username) > max_text_length:
        raise ValueError("Invalid username")
    if not isinstance(password, str) or len(password) > max_text_length:
        raise ValueError("Invalid password")
    if (
        not isinstance(sensitive_file, str)
        or not sensitive_file
        or len(sensitive_file) > max_file_length
        or sensitive_file in {".", ".."}
        or "/" in sensitive_file
        or "\\" in sensitive_file
        or any(ord(char) < 32 or ord(char) == 127 for char in sensitive_file)
    ):
        raise ValueError("Invalid filename")

    try:
        socket.inet_pton(socket.AF_INET, hostname)
        address_family = socket.AF_INET
    except OSError:
        try:
            socket.inet_pton(socket.AF_INET6, hostname)
            address_family = socket.AF_INET6
        except OSError:
            if not re.fullmatch(r"(?=.{1,253}\Z)[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", hostname):
                raise ValueError("Invalid hostname")
            address_family = socket.AF_INET

    if address_family == socket.AF_INET:
        try:
            addresses = socket.getaddrinfo(hostname, 21, socket.AF_INET, socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise OSError("Unable to resolve FTP server") from exc
    else:
        try:
            addresses = socket.getaddrinfo(hostname, 21, socket.AF_INET6, socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise OSError("Unable to resolve FTP server") from exc

    if not addresses:
        raise OSError("Unable to resolve FTP server")
    for address in addresses:
        ip = address[4][0]
        parsed = ipaddress.ip_address(ip)
        if not parsed.is_global:
            raise ValueError("FTP server must resolve to a public address")

    destination = os.path.realpath(os.path.join(os.getcwd(), sensitive_file))
    current_directory = os.path.realpath(os.getcwd())
    if os.path.commonpath((current_directory, destination)) != current_directory:
        raise ValueError("Invalid destination path")

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    file_descriptor = os.open(destination, flags, 0o600)

    ftp = None
    try:
        ftp = ftplib.FTP(timeout=timeout_seconds)
        ftp.connect(hostname, 21, timeout=timeout_seconds)
        ftp.login(username, password)
        with os.fdopen(file_descriptor, "wb") as output_file:
            file_descriptor = -1
            ftp.retrbinary(f"RETR {sensitive_file}", output_file.write)
    except (ftplib.all_errors, OSError) as exc:
        if file_descriptor >= 0:
            os.close(file_descriptor)
        try:
            os.unlink(destination)
        except FileNotFoundError:
            pass
        raise OSError("FTP download failed") from exc
    finally:
        if ftp is not None:
            try:
                ftp.quit()
            except ftplib.all_errors:
                ftp.close()