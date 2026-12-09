import paramiko
import os

def downloadFile(hostname, username, password, sensitive_file):
    # Validate input parameters
    if not isinstance(hostname, str) or not hostname:
        raise ValueError('Invalid hostname')
    if not isinstance(username, str) or not username:
        raise ValueError('Invalid username')
    if not isinstance(password, str) or not password:
        raise ValueError('Invalid password')
    if not isinstance(sensitive_file, str) or not sensitive_file:
        raise ValueError('Invalid file name')
    
    # Ensure the destination file path is secure
    safe_file_path = os.path.join(os.getcwd(), os.path.basename(sensitive_file))
    if not os.path.commonpath((os.getcwd(), safe_file_path)) == os.getcwd():
        raise ValueError('Invalid file path')
    
    # Connect to the SFTP server
    transport = paramiko.Transport((hostname, 22))
    try:
        transport.connect(username=username, password=password)
        sftp = paramiko.SFTPClient.from_transport(transport)
        
        # Download the file
        sftp.get(sensitive_file, safe_file_path)
    except Exception as e:
        raise Exception(f'Failed to download file: {e}')
    finally:
        transport.close()