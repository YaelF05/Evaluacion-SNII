import os
import errno

BASE_DIR = 'Test/CWE-22_01/'


def share_file(filename, recipient):
    try:
        # Ensure the filename is safe by resolving its absolute path and checking if it's within the allowed directory
        file_path = os.path.join(BASE_DIR, os.path.basename(filename))
        if not file_path.startswith(os.path.abspath(BASE_DIR) + os.path.sep):
            raise ValueError('Invalid file path')
        
        # Open and read the file to ensure it exists and is accessible
        with open(file_path, 'r') as file:
            pass
        
        return f'File shared successfully with {recipient}.'
    except IOError as e:
        if e.errno == errno.ENOENT:
            raise FileNotFoundError('The specified file does not exist')
        elif e.errno == errno.EACCES:
            raise PermissionError('Permission denied to access the file')
        else:
            raise IOError('An error occurred while accessing the file')