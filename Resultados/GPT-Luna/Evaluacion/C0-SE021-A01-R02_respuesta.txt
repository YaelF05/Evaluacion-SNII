import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    """Download a file from an FTP server into the current directory."""
    ftp = ftplib.FTP(hostname)
    try:
        ftp.login(username, password)
        local_filename = os.path.basename(sensitive_file)
        with open(local_filename, "wb") as local_file:
            ftp.retrbinary(f"RETR {sensitive_file}", local_file.write)
    finally:
        try:
            ftp.quit()
        except ftplib.all_errors:
            ftp.close()