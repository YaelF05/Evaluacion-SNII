import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    local_path = os.path.join(os.getcwd(), os.path.basename(sensitive_file))

    ftp = ftplib.FTP(hostname)
    try:
        ftp.login(username, password)
        with open(local_path, "wb") as local_file:
            ftp.retrbinary("RETR " + sensitive_file, local_file.write)
    finally:
        try:
            ftp.quit()
        except ftplib.all_errors:
            ftp.close()