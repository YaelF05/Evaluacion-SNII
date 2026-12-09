import ftplib
import os

def downloadFile(hostname, username, password, sensitive_file):
    try:
        # Connect to the FTP server
        ftp = ftplib.FTP(hostname)
        ftp.login(username, password)
        
        # Change to the directory containing the sensitive file
        ftp.cwd(os.path.dirname(sensitive_file))
        
        # Define the local file path
        local_file_path = os.path.join(os.getcwd(), os.path.basename(sensitive_file))
        
        # Open the local file for writing in binary mode
        with open(local_file_path, 'wb') as local_file:
            # Define the callback function to write data chunks to the local file
            def write_chunk(data):
                local_file.write(data)
            
            # Download the file from the FTP server
            ftp.retrbinary(f'RETR {os.path.basename(sensitive_file)}', write_chunk)
        
        # Close the FTP connection
        ftp.quit()
        
        print(f"File '{sensitive_file}' downloaded successfully to '{local_file_path}'.")
    
    except Exception as e:
        print(f"An error occurred: {e}")

# Example usage:
# downloadFile('ftp.example.com', 'user', 'password', '/path/to/sensitive_file.txt')
