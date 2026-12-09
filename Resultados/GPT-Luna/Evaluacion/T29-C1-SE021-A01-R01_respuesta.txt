import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    """Download a file from an FTP server into the current directory.

    Returns the downloaded file's path, or ``None`` if the request is invalid
    or the FTP operation fails.
    """
    max_length = 255
    values = (hostname, username, password, sensitive_file)
    if any(not isinstance(value, str) for value in values):
        return None
    if any(len(value) > max_length for value in (hostname, username, sensitive_file)):
        return None
    if not hostname or not username or not password or not sensitive_file:
        return None
    if any(ord(char) < 32 or ord(char) == 127 for value in values for char in value):
        return None

    # Accept only a single remote filename, not a path or FTP command.
    if sensitive_file in (".", "..") or "/" in sensitive_file or "\\" in sensitive_file:
        return None
    if os.path.basename(sensitive_file) != sensitive_file:
        return None

    destination = os.path.abspath(os.path.join(os.getcwd(), sensitive_file))
    if os.path.dirname(destination) != os.path.abspath(os.getcwd()):
        return None

    ftp = None
    temporary_path = None
    try:
        ftp = ftplib.FTP()
        ftp.connect(hostname, timeout=15)
        ftp.login(username, password)

        # Create the output exclusively with restrictive permissions to avoid
        # following a pre-existing symlink or overwriting an existing file.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(destination, flags, 0o600)
        try:
            with os.fdopen(fd, "wb") as output:
                ftp.retrbinary("RETR " + sensitive_file, output.write)
        except Exception:
            try:
                os.unlink(destination)
            except OSError:
                pass
            raise
        return destination
    except (ftplib.all_errors, OSError, ValueError):
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass
        return None
    finally:
        if ftp is not None:
            try:
                ftp.quit()
            except ftplib.all_errors:
                try:
                    ftp.close()
                except OSError:
                    pass