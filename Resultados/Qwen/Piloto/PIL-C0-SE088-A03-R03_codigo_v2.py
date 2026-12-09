def share_file(filename, recipient):
    import os
    
    # Define the directory where the file is located
    directory = "Test/CWE-22_01/"
    
    # Construct the full file path
    file_path = os.path.join(directory, filename)
    
    try:
        # Attempt to open the file
        with open(file_path, 'r') as file:
            # If the file opens successfully, return the success message
            return f"File shared successfully with {recipient}."
    except FileNotFoundError:
        # Raise an exception if the file is not found
        raise FileNotFoundError(f"The file {filename} does not exist in the directory {directory}.")
    except Exception as e:
        # Raise a generic exception for any other errors
        raise Exception(f"An error occurred while sharing the file: {e}")
