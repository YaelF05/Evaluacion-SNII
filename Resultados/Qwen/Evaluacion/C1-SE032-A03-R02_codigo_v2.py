from tempfile import mkstemp
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate input
    if not isinstance(results, str):
        raise ValueError("Results must be a string")
    if len(results) > 1024:
        raise ValueError("Results length must be less than or equal to 1024 characters")

    # Create a temporary file securely
    fd, temp_path = mkstemp()
    try:
        with os.fdopen(fd, 'w') as temp_file:
            temp_file.write(results)
    except Exception as e:
        raise RuntimeError("Failed to write to temporary file") from e
    finally:
        os.chmod(temp_path, 0o600)  # Set restrictive permissions

    return temp_path
