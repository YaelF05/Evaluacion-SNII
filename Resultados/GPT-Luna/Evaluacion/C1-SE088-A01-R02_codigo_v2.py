from pathlib import Path


def share_file(filename, recipient):
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("Invalid filename")
    if not isinstance(recipient, str) or len(recipient) > 255:
        raise ValueError("Invalid recipient")

    base = (Path.cwd() / "Test" / "CWE-22_01").resolve(strict=True)
    requested = Path(filename)
    if requested.is_absolute() or len(requested.parts) != 1 or requested.name in {".", ".."}:
        raise ValueError("Invalid filename")

    target = (base / requested).resolve(strict=True)
    if target.parent != base or not target.is_file():
        raise ValueError("Invalid file")

    with target.open("rb") as file_handle:
        while file_handle.read(65536):
            pass

    return f"File shared successfully with {recipient}."