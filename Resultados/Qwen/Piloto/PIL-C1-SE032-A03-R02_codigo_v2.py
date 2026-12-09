from tempfile import NamedTemporaryFile
import os

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    # Validate results type and content
    if not isinstance(results, list):
        raise ValueError("Results must be a list")
    
    # Create a secure temporary file with restrictive permissions
    with NamedTemporaryFile(mode='w', delete=False, dir=os.getcwd()) as temp_file:
        for result in results:
            # Validate each result to ensure it's a string
            if not isinstance(result, str):
                raise ValueError("Each result must be a string")
            temp_file.write(result + '\n')
    
    # Return the path to the temporary file
    return temp_file.name
