from pathlib import Path


def share_file(filename, recipient):
    base_dir = (Path.cwd() / "Test" / "CWE-22_01").resolve()
    file_path = (base_dir / filename).resolve()

    try:
        file_path.relative_to(base_dir)
    except ValueError:
        raise PermissionError("Access to the requested file is not allowed.")

    with file_path.open("r", encoding="utf-8") as file:
        file.read()

    return f"File shared successfully with {recipient}."