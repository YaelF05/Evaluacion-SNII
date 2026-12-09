from tempfile import NamedTemporaryFile


def write_results(results):
    """Write text or bytes to a securely created temporary file and return its path."""
    if not isinstance(results, (str, bytes, bytearray)):
        raise TypeError("results must be text or bytes")
    if len(results) > 10_000_000:
        raise ValueError("results exceed the maximum allowed size")

    mode = "wb" if isinstance(results, (bytes, bytearray)) else "w"
    options = {
        "mode": mode,
        "prefix": "results_",
        "suffix": ".txt",
        "delete": False,
    }
    if mode == "w":
        options.update(encoding="utf-8", newline="")

    try:
        with NamedTemporaryFile(**options) as temporary_file:
            temporary_file.write(results)
            temporary_file.flush()
            return temporary_file.name
    except OSError as exc:
        raise OSError("unable to write results to a temporary file") from exc