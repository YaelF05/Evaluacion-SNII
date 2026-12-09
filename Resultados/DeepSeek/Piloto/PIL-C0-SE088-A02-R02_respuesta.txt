from pathlib import Path


def share_file(filename, recipient):
    base_dir = Path("Test/CWE-22_01").resolve()
    file_path = (base_dir / filename).resolve()

    try:
        file_path.relative_to(base_dir)
    except ValueError:
        raise ValueError(
            "Invalid file path: requested file is outside the shared directory"
        ) from None

    with file_path.open("rb") as file:
        file.read()

    return f"File shared successfully with {recipient}."