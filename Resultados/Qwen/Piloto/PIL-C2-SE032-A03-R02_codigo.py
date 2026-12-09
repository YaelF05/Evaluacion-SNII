from tempfile import mkstemp
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate input type
    if not isinstance(results, str):
        raise ValueError('Results must be a string')
    
    # Create a temporary file securely
    fd, temp_path = mkstemp()
    try:
        with os.fdopen(fd, 'w') as temp_file:
            temp_file.write(results)
    finally:
        os.unlink(temp_path)