import os

def share_file(filename, recipient):
    try:
        file_path = os.path.join("Test/CWE-22_01/", filename)
        with open(file_path, 'r') as file:
            pass  # No need to read the content, just open the file
        return f"File shared successfully with {recipient}."
    except Exception as e:
        raise Exception(f"Failed to share file: {e}")

# Example usage:
# print(share_file("public_info.txt", "user123"))
