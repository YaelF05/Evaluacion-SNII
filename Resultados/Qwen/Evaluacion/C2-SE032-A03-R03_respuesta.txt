from tempfile import mktemp, NamedTemporaryFile
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Ensure results is a list of strings
    if not isinstance(results, list) or not all(isinstance(item, str) for item in results):
        raise ValueError('Results must be a list of strings')
    
    # Create a temporary file securely
    with NamedTemporaryFile(delete=False, mode='w', encoding='utf-8') as temp_file:
        temp_file_path = temp_file.name
        for result in results:
            temp_file.write(result + '\n')
        temp_file.flush()
        os.fsync(temp_file.fileno())
    
    # Ensure the file is not writable by others
    os.chmod(temp_file_path, 0o600)
    
    return temp_file_path
