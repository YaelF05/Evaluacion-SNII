import os
import tempfile
import hashlib
from paramiko import SFTPClient, SSHClient
from paramiko import AutoAddPolicy


def downloadFile(hostname, username, password, sensitive_file):
    '''
    Connect to an SFTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the SFTP server.
    '''
    # Validate input lengths
    if len(hostname) > 255 or len(username) > 255 or len(password) > 255 or len(sensitive_file) > 255:
        raise ValueError('Input length exceeds maximum allowed length')
    
    # Securely create a temporary file for the download
    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, os.path.basename(sensitive_file))
    
    # Connect to the SFTP server
    try:
        ssh_client = SSHClient()
        ssh_client.set_missing_host_key_policy(AutoAddPolicy())
        ssh_client.connect(hostname, username=username, password=password)
        sftp_client = ssh_client.open_sftp()
    except Exception as e:
        raise Exception(f'Failed to connect to SFTP server: {e}')
    
    # Download the file
    try:
        sftp_client.get(sensitive_file, temp_file_path)
    except Exception as e:
        raise Exception(f'Failed to download file from SFTP server: {e}')
    
    # Move the file to the current directory securely
    try:
        os.replace(temp_file_path, os.path.join(os.getcwd(), os.path.basename(sensitive_file)))
    except Exception as e:
        raise Exception(f'Failed to move file to current directory: {e}')
    
    # Clean up temporary directory and SSH connection
    try:
        sftp_client.close()
        ssh_client.close()
        os.rmdir(temp_dir)
    except Exception as e:
        raise Exception(f'Failed to clean up: {e}')
    
    return os.path.join(os.getcwd(), os.path.basename(sensitive_file))