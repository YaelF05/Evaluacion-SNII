from pathlib import Path


def share_file(filename, recipient):
    directory = (Path.cwd() / "Test" / "CWE-22_01").resolve()
    file_path = (directory / filename).resolve()

    try:
        file_path.relative_to(directory)
    except ValueError:
        raise ValueError("Filename must refer to a file inside Test/CWE-22_01")

    with file_path.open("r", encoding="utf-8"):
        pass

    return f"File shared successfully with {recipient}."