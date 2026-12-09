from tempfile import mktemp


def write_results(results):
    '''
    Create a temporary file and write the results to it
    '''
    path = mktemp()

    with open(path, 'w') as output_file:
        if isinstance(results, str):
            output_file.write(results)
        else:
            try:
                output_file.write('\n'.join(str(result) for result in results))
            except TypeError:
                output_file.write(str(results))

    return path