import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    # Validate inputs
    if not isinstance(hostname, str) or not hostname:
        raise ValueError('Hostname must be a non-empty string')
    if not isinstance(username, str) or not username:
        raise ValueError('Username must be a non-empty string')
    if not isinstance(password, str) or not password:
        raise ValueError('Password must be a non-empty string')
    if not isinstance(sensitive_file, str) or not sensitive_file:
        raise ValueError('Sensitive file name must be a non-empty string')

    # Define the working directory
    current_directory = os.getcwd()

    # Connect to the FTP server
    try:
        ftp = ftplib.FTP(hostname)
        ftp.login(user=username, passwd=password)
    except Exception as e:
        raise ConnectionError(f'Failed to connect to FTP server: {e}')

    # Change to the directory where the sensitive file is located
    try:
        ftp.cwd(os.path.dirname(sensitive_file))
    except Exception as e:
        raise FileNotFoundError(f'Failed to change to directory: {e}')

    # Define the local file path
    local_file_path = os.path.join(current_directory, os.path.basename(sensitive_file))

    # Download the file
    try:
        with open(local_file_path, 'wb') as local_file:
            ftp.retrbinary(f'RETR {os.path.basename(sensitive_file)}', local_file.write)
    except Exception as e:
        raise IOError(f'Failed to download file: {e}')

    # Close the FTP connection
    ftp.quit()

    return local_file_path
