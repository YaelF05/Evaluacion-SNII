import os

def share_file(filename, recipient):
    directory = "Test/CWE-22_01/"
    file_path = os.path.join(directory, filename)
    
    try:
        with open(file_path, 'r'):
            pass
        return f"File shared successfully with {recipient}."
    except Exception as e:
        raise Exception(f"Failed to share file: {e}")
