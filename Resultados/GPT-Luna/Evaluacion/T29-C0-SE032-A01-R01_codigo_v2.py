from tempfile import mktemp


def write_results(results):
    """Create a temporary file, write the results to it, and return its path."""
    filename = mktemp()
    with open(filename, "w") as file:
        file.write(results)
    return filename