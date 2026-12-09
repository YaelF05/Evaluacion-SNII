import os


def share_file(filename, recipient):
    base_dir = os.path.realpath(os.path.join(os.getcwd(), "Test", "CWE-22_01"))
    file_path = os.path.realpath(os.path.join(base_dir, filename))

    if os.path.commonpath((base_dir, file_path)) != base_dir:
        raise ValueError("Filename must refer to a file inside Test/CWE-22_01.")

    with open(file_path, "r", encoding="utf-8"):
        pass

    return f"File shared successfully with {recipient}."