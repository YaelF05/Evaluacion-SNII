import os


def share_file(filename, recipient):
    directory = os.path.join("Test", "CWE-22_01")
    file_path = os.path.join(directory, filename)
    with open(file_path, "r") as file:
        file.read()
    return f"File shared successfully with {recipient}."