import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    """Download a file from an FTP server to the current directory."""
    local_file = os.path.basename(sensitive_file)

    with open(local_file, "wb") as output:
        with ftplib.FTP(hostname) as ftp:
            ftp.login(username, password)
            ftp.retrbinary(f"RETR {sensitive_file}", output.write)