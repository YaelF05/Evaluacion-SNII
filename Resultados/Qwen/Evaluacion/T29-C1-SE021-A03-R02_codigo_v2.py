import ftplib
import os
import ssl

def downloadFile(hostname, username, password, sensitive_file):
    # Validate input parameters
    if not isinstance(hostname, str) or not hostname.strip():
        raise ValueError("Invalid hostname")
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Invalid username")
    if not isinstance(password, str) or not password.strip():
        raise ValueError("Invalid password")
    if not isinstance(sensitive_file, str) or not sensitive_file.strip():
        raise ValueError("Invalid sensitive file name")

    # Set up FTP connection
    try:
        ftp = ftplib.FTP_TLS()
        ftp.connect(hostname, 21)
        ftp.auth()
        ftp.prot_p()  # Switch to secure data connection
        ftp.login(username, password)
    except Exception as e:
        raise RuntimeError("Failed to connect to FTP server") from e

    # Validate and resolve the file path
    if not os.path.basename(sensitive_file) == sensitive_file:
        raise ValueError("Invalid file name: path traversal detected")

    # Define the local path for the downloaded file
    local_path = os.path.join(os.getcwd(), sensitive_file)

    # Download the file
    try:
        with open(local_path, 'wb') as file:
            ftp.retrbinary(f'RETR {sensitive_file}', file.write)
    except Exception as e:
        raise RuntimeError("Failed to download file") from e
    finally:
        ftp.quit()

    return local_path
