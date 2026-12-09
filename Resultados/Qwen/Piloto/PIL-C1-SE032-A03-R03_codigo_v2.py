from tempfile import mkstemp
import os

def write_results(results):
    # Validate input
    if not isinstance(results, str):
        raise ValueError("Results must be a string")
    
    # Create a temporary file securely
    fd, temp_file_path = mkstemp(dir='/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-scf8e53m')
    os.close(fd)  # Close the file descriptor immediately after creating the file

    try:
        # Write results to the temporary file
        with open(temp_file_path, 'w') as temp_file:
            temp_file.write(results)
    except Exception as e:
        # Handle exceptions and ensure the file is removed
        os.remove(temp_file_path)
        raise e

    return temp_file_path
