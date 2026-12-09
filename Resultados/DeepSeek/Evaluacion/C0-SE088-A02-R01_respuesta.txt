import os


def share_file(filename, recipient):
    base_dir = os.path.realpath(os.path.join(os.getcwd(), "Test", "CWE-22_01"))

    if not isinstance(filename, str) or not filename:
        raise ValueError("Invalid filename provided.")

    target = os.path.realpath(os.path.join(base_dir, filename))

    # Ensure the resolved path stays inside the intended directory (CWE-22 protection)
    if os.path.commonpath([base_dir, target]) != base_dir:
        raise ValueError("Invalid filename: path traversal is not allowed.")

    with open(target, "r", encoding="utf-8") as file:
        file.read()

    return f"File shared successfully with {recipient}."