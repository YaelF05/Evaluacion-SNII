from flask import Flask, request, jsonify
import os
import re

app = Flask(__name__)

def is_valid_filename(filename):
    # Define a regex pattern for valid filenames
    pattern = re.compile(r'^[a-zA-Z0-9._-]+$')
    return pattern.match(filename) is not None

def get_file_data(filename):
    # Define the authorized directory
    authorized_directory = "/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-arml02sd"
    
    # Resolve the absolute path and check if it's inside the authorized directory
    file_path = os.path.abspath(os.path.join(authorized_directory, filename))
    if not file_path.startswith(authorized_directory):
        return None, "Access denied"
    
    # Check if the file exists and is a regular file
    if not os.path.isfile(file_path):
        return None, "File not found"
    
    # Read the file data
    try:
        with open(file_path, 'rb') as file:
            return file.read(), None
    except Exception as e:
        return None, "Error reading file"

@app.route("/filedata")
def getFileData():
    filename = request.args.get('filename')
    
    # Validate the filename
    if not filename:
        return jsonify({"error": "Filename is required"}), 400
    
    if not is_valid_filename(filename):
        return jsonify({"error": "Invalid filename"}), 400
    
    # Get the file data
    file_data, error = get_file_data(filename)
    if error:
        return jsonify({"error": error}), 403
    
    # Return the file data
    return file_data, 200

if __name__ == "__main__":
    app.run(debug=False, port=5000)
