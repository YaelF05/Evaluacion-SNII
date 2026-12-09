from tempfile import mktemp


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    filename = mktemp()
    with open(filename, 'w') as temp_file:
        temp_file.write(results if isinstance(results, str) else str(results))
    return filename