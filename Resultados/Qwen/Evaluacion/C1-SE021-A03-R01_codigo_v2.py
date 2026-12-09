import ftplib
import os
import tempfile

def downloadFile(hostname, username, password, sensitive_file):
    # Validate input parameters
    if not isinstance(hostname, str) or not isinstance(username, str) or not isinstance(password, str) or not isinstance(sensitive_file, str):
        raise ValueError("All parameters must be strings.")
    
    if not hostname or not username or not password or not sensitive_file:
        raise ValueError("All parameters must be non-empty strings.")
    
    # Ensure the sensitive file path is secure
    if not sensitive_file.isalnum() or ".." in sensitive_file:
        raise ValueError("Invalid file name.")
    
    # Create a secure temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        # Set the secure temporary directory as the working directory
        os.chdir(temp_dir)
        
        try:
            # Connect to the FTP server
            ftp = ftplib.FTP(hostname, timeout=10)
            
            # Login to the FTP server
            ftp.login(user=username, passwd=password)
            
            # Change to the directory containing the sensitive file
            ftp.cwd(os.path.dirname(sensitive_file))
            
            # Download the sensitive file
            local_file_path = os.path.join(temp_dir, os.path.basename(sensitive_file))
            with open(local_file_path, 'wb') as local_file:
                ftp.retrbinary(f'RETR {os.path.basename(sensitive_file)}', local_file.write)
            
            # Close the FTP connection
            ftp.quit()
            
            # Return the path to the downloaded file
            return local_file_path
        
        except ftplib.all_errors as e:
            raise Exception(f"FTP error: {e}")
