from pathlib import Path


def share_file(filename, recipient):
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("Invalid filename")
    if not isinstance(recipient, str) or not recipient or len(recipient) > 255:
        raise ValueError("Invalid recipient")

    base_dir = (Path.cwd() / "Test" / "CWE-22_01").resolve(strict=True)
    requested_path = Path(filename)
    if requested_path.name != filename or filename in {".", ".."}:
        raise ValueError("Filename must be a single file name")

    target = (base_dir / filename).resolve(strict=True)
    if not target.is_relative_to(base_dir):
        raise ValueError("File must be inside the authorized directory")

    with target.open("rb") as file_handle:
        file_handle.read(1)

    return f"File shared successfully with {recipient}."