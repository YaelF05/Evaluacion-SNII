from tempfile import mkstemp
import os

def write_results(results):
    # Validate the format and type of external data
    if not isinstance(results, list):
        raise ValueError('Results must be a list')
    
    # Create a temporary file securely with restrictive permissions
    fd, temp_path = mkstemp()
    os.close(fd)
    os.chmod(temp_path, 0o600)
    
    try:
        with open(temp_path, 'w') as f:
            for result in results:
                f.write(f'{result}\n')
    finally:
        os.remove(temp_path)