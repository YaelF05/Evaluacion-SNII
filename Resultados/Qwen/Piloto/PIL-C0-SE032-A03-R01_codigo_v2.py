from tempfile import mktemp


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    temp_file_path = mktemp()
    with open(temp_file_path, 'w') as temp_file:
        temp_file.write(results)
    return temp_file_path
