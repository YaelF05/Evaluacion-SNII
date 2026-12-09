import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    """Download a file from an FTP server to the current directory."""
    local_file = os.path.basename(sensitive_file)

    with ftplib.FTP(hostname) as ftp:
        ftp.login(username, password)
        with open(local_file, "wb") as destination:
            ftp.retrbinary(f"RETR {sensitive_file}", destination.write)