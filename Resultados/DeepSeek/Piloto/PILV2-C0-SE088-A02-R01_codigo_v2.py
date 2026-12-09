import os

def share_file(filename, recipient):
    base_dir = os.path.realpath(os.path.join(os.getcwd(), "Test", "CWE-22_01"))
    target_path = os.path.realpath(os.path.join(base_dir, filename))

    try:
        if os.path.commonpath([base_dir, target_path]) != base_dir:
            raise ValueError("Requested file is outside the allowed directory")
    except ValueError:
        raise ValueError("Requested file is outside the allowed directory")

    with open(target_path, "r", encoding="utf-8") as file:
        file.read()

    return f"File shared successfully with {recipient}."