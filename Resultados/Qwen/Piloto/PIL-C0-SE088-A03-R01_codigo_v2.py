def share_file(filename, recipient):
    import os

    # Define the directory path
    directory = os.path.join(os.getcwd(), "Test", "CWE-22_01")

    # Construct the full file path
    file_path = os.path.join(directory, filename)

    try:
        # Attempt to open the file
        with open(file_path, 'r') as file:
            pass  # No need to read the content, just open to check existence

        # Return the success message
        return f"File shared successfully with {recipient}."

    except FileNotFoundError:
        raise FileNotFoundError(f"The file {filename} does not exist in the directory {directory}.")
    except Exception as e:
        raise Exception(f"An error occurred while sharing the file: {e}")
