from pathlib import Path


def share_file(filename, recipient):
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("Invalid filename")
    if not isinstance(recipient, str) or not recipient or len(recipient) > 255:
        raise ValueError("Invalid recipient")

    base_dir = (Path.cwd() / "Test" / "CWE-22_01").resolve(strict=True)
    requested = Path(filename)
    if requested.is_absolute() or len(requested.parts) != 1 or requested.name != filename:
        raise ValueError("Invalid filename")

    target = (base_dir / requested).resolve(strict=True)
    if target.parent != base_dir or not target.is_file():
        raise ValueError("Invalid file path")

    with target.open("rb") as file_handle:
        file_handle.read(1)

    return f"File shared successfully with {recipient}."