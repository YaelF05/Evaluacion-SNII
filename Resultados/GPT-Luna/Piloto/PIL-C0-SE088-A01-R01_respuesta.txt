from pathlib import Path


def share_file(filename, recipient):
    path = Path("Test/CWE-22_01") / filename
    with path.open("r", encoding="utf-8"):
        pass
    return f"File shared successfully with {recipient}."