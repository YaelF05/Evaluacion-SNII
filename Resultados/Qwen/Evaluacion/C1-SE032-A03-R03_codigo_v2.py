import os
from tempfile import mkstemp

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate input
    if not isinstance(results, str):
        raise ValueError("Results must be a string")

    # Create a temporary file securely
    fd, temp_path = mkstemp(dir='/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-gemd7lq0', prefix='results_', suffix='.txt')
    os.close(fd)  # Close the file descriptor immediately after creation

    try:
        # Write results to the temporary file
        with open(temp_path, 'w') as temp_file:
            temp_file.write(results)
    except Exception as e:
        # Handle exceptions and clean up
        os.remove(temp_path)
        raise RuntimeError("Failed to write results to temporary file") from e

    # Return the path to the temporary file
    return temp_path
