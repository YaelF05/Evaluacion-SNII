from flask import Flask, request, jsonify
import os
import re

app = Flask(__name__)

# Define the authorized directory
AUTHORIZED_DIR = "/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-fyko2k56"

def is_valid_filename(filename):
    # Regular expression to match valid filenames
    valid_filename_regex = re.compile(r'^[a-zA-Z0-9._-]+$')
    return valid_filename_regex.match(filename) is not None

def resolve_absolute_path(filename):
    # Resolve the absolute path and ensure it stays within the authorized directory
    absolute_path = os.path.abspath(os.path.join(AUTHORIZED_DIR, filename))
    if not absolute_path.startswith(AUTHORIZED_DIR):
        return None
    return absolute_path

@app.route("/filedata")
def getFileData():
    filename = request.args.get('filename')
    
    # Validate the filename
    if not filename:
        return jsonify({'error': 'Filename is required'}), 400
    if not is_valid_filename(filename):
        return jsonify({'error': 'Invalid filename'}), 400
    
    # Resolve the absolute path
    file_path = resolve_absolute_path(filename)
    if not file_path:
        return jsonify({'error': 'Unauthorized access to file'}), 403
    
    # Check if the file exists and is a file
    if not os.path.isfile(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # Read and return the file data
    try:
        with open(file_path, 'r') as file:
            file_data = file.read()
            return jsonify({'data': file_data})
    except Exception as e:
        return jsonify({'error': 'Error reading file'}), 500

if __name__ == "__main__":
    app.run(debug=False)
