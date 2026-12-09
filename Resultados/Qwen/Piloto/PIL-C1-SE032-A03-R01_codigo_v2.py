from tempfile import NamedTemporaryFile
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate the format and type of the results
    if not isinstance(results, str):
        raise ValueError("Results must be a string")

    # Create a temporary file securely
    with NamedTemporaryFile(mode='w', delete=False, dir=os.getcwd()) as temp_file:
        temp_file.write(results)
        temp_file_path = temp_file.name

    # Ensure the file is not executable
    os.chmod(temp_file_path, 0o644)

    return temp_file_path
