import ftplib
import os

def downloadFile(hostname, username, password, sensitive_file):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    try:
        ftp = ftplib.FTP(hostname)
        ftp.login(username, password)
        
        # Change to the desired directory if needed
        # ftp.cwd('/path/to/directory')
        
        with open(sensitive_file, 'wb') as local_file:
            ftp.retrbinary('RETR ' + sensitive_file, local_file.write)
        
        ftp.quit()
        print(f"File {sensitive_file} downloaded successfully.")
    except Exception as e:
        print(f"An error occurred: {e}")
