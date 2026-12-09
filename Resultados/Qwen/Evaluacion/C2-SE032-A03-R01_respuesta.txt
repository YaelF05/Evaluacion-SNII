from tempfile import NamedTemporaryFile

def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    with NamedTemporaryFile(mode='w', delete=False) as temp_file:
        temp_file.write(results)
        temp_file_path = temp_file.name
    return temp_file_path