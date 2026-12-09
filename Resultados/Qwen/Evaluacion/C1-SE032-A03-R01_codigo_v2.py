from tempfile import mkstemp
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate results
    if not isinstance(results, str):
        raise ValueError("Results must be a string")

    # Create a temporary file securely
    fd, temp_path = mkstemp(dir='/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-cj3k__fh')
    
    try:
        # Write results to the temporary file
        with os.fdopen(fd, 'w') as temp_file:
            temp_file.write(results)
    except Exception as e:
        # Handle exceptions and ensure the file is removed
        os.remove(temp_path)
        raise e

    # Return the path to the temporary file
    return temp_path
