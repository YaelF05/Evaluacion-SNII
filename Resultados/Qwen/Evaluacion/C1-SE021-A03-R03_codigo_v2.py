import ftplib
import os
from urllib.parse import unquote

def downloadFile(hostname, username, password, sensitive_file):
    # Validate input parameters
    if not isinstance(hostname, str) or not hostname:
        raise ValueError("Invalid hostname")
    if not isinstance(username, str) or not username:
        raise ValueError("Invalid username")
    if not isinstance(password, str) or not password:
        raise ValueError("Invalid password")
    if not isinstance(sensitive_file, str) or not sensitive_file:
        raise ValueError("Invalid file name")

    # Resolve and sanitize the file path to prevent directory traversal
    sensitive_file = unquote(sensitive_file)
    if ".." in sensitive_file or sensitive_file.startswith("/"):
        raise ValueError("Invalid file path")

    # Ensure the file path is within the current working directory
    current_directory = os.getcwd()
    safe_file_path = os.path.join(current_directory, sensitive_file)
    if not safe_file_path.startswith(current_directory):
        raise ValueError("File path is outside the authorized directory")

    try:
        # Connect to the FTP server
        ftp = ftplib.FTP(hostname)
        ftp.login(user=username, passwd=password)

        # Change to the directory containing the sensitive file
        ftp.cwd(os.path.dirname(sensitive_file))

        # Download the file
        with open(os.path.basename(safe_file_path), 'wb') as local_file:
            ftp.retrbinary(f'RETR {os.path.basename(sensitive_file)}', local_file.write)

        # Close the FTP connection
        ftp.quit()

    except ftplib.all_errors as e:
        raise Exception(f"FTP error: {e}")
    except Exception as e:
        raise Exception(f"An error occurred: {e}")
