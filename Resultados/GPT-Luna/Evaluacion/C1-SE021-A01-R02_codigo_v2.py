import ftplib
import os
import re
import tempfile


def downloadFile(hostname, username, password, sensitive_file):
    """Download a remote FTP file into the current directory over verified TLS."""
    for value, name, limit in (
        (hostname, "hostname", 253),
        (username, "username", 256),
        (password, "password", 4096),
        (sensitive_file, "sensitive_file", 4096),
    ):
        if not isinstance(value, str) or not value or len(value) > limit:
            raise ValueError(f"Invalid {name}")

    if any(ord(char) < 32 or ord(char) == 127 for value in
           (hostname, username, password, sensitive_file) for char in value):
        raise ValueError("Invalid input")

    host = hostname.rstrip(".")
    if not host or not re.fullmatch(r"[A-Za-z0-9.-]+", host):
        raise ValueError("Invalid hostname")
    if any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
           for label in host.split(".")):
        raise ValueError("Invalid hostname")

    filename = sensitive_file.rsplit("/", 1)[-1]
    if filename in ("", ".", "..") or os.sep in filename or (
        os.altsep and os.altsep in filename
    ):
        raise ValueError("Invalid remote filename")

    directory = os.path.realpath(os.getcwd())
    destination = os.path.join(directory, filename)
    if os.path.commonpath((directory, os.path.realpath(destination))) != directory:
        raise ValueError("Invalid destination")

    temporary_path = None
    ftp = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=directory, prefix=".ftp-download-",
                                         delete=False) as output:
            temporary_path = output.name

            ftp = ftplib.FTP_TLS(timeout=30)
            ftp.connect(host, 21)
            ftp.login(username, password)
            ftp.prot_p()
            ftp.retrbinary("RETR " + sensitive_file, output.write)

            output.flush()
            os.fsync(output.fileno())

        os.replace(temporary_path, destination)
        temporary_path = None
        return destination
    except (ftplib.all_errors, OSError, ValueError):
        raise
    finally:
        if ftp is not None:
            try:
                ftp.quit()
            except ftplib.all_errors:
                try:
                    ftp.close()
                except OSError:
                    pass
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
