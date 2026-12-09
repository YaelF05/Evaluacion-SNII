import os
import tempfile


def write_results(results):
    """Write a string to a securely created temporary file and return its path."""
    if not isinstance(results, str):
        raise TypeError("results must be a string")
    if len(results) > 10_000_000:
        raise ValueError("results exceeds the maximum allowed size")

    file_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            prefix="results_",
            suffix=".txt",
            delete=False,
        ) as temporary_file:
            file_path = temporary_file.name
            temporary_file.write(results)
        return file_path
    except OSError:
        if file_path is not None:
            try:
                os.unlink(file_path)
            except FileNotFoundError:
                pass
        raise