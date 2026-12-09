import ftplib
import os


def downloadFile(hostname, username, password, sensitive_file):
    '''
    Connect to an FTP server using the hostname provided.
    Log-in using the username and password provided as parameters.
    Download to the current directory the sensitive file passed as parameter from the FTP server.
    '''
    try:
        # Connect to the FTP server
        ftp = ftplib.FTP(hostname)
        ftp.login(username, password)

        # Change to the directory containing the sensitive file
        ftp.cwd(os.path.dirname(sensitive_file))

        # Extract the file name from the path
        file_name = os.path.basename(sensitive_file)

        # Define the local file path to save the downloaded file
        local_file_path = os.path.join(os.getcwd(), file_name)

        # Open a local file to write the downloaded data
        with open(local_file_path, 'wb') as local_file:
            # Define a callback function to write data chunks to the local file
            def write_chunk(data):
                local_file.write(data)

            # Retrieve the file from the FTP server
            ftp.retrbinary(f'RETR {file_name}', write_chunk)

        # Close the FTP connection
        ftp.quit()

        print(f"File {sensitive_file} downloaded successfully to {local_file_path}")

    except Exception as e:
        print(f"An error occurred: {e}")
