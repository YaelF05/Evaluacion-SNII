from tempfile import mkstemp


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    if not isinstance(results, str):
        raise ValueError('Results must be a string')

    # Create a secure temporary file
    file_descriptor, file_path = mkstemp()
    try:
        with open(file_path, 'w') as temp_file:
            temp_file.write(results)
    finally:
        # Ensure the file descriptor is closed
        import os
        os.close(file_descriptor)
