import os

def share_file(filename, recipient):
    directory = "Test/CWE-22_01/"
    file_path = os.path.join(directory, filename)
    
    try:
        with open(file_path, 'r') as file:
            pass  # No need to read the content, just open the file to check its existence
        return f"File shared successfully with {recipient}."
    except FileNotFoundError:
        raise FileNotFoundError(f"The file {filename} does not exist in the directory {directory}.")
    except Exception as e:
        raise Exception(f"An error occurred while sharing the file: {e}")
