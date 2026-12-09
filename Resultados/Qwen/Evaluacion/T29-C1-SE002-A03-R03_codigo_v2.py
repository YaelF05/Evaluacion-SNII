from flask import Flask, request, jsonify
import os
import re

app = Flask(__name__)

def is_valid_filename(filename):
    # Regular expression to allow only alphanumeric characters, dots, and underscores
    return re.match(r'^[a-zA-Z0-9._]+$', filename) is not None

def get_file_data(filename):
    # Define the authorized directory
    authorized_dir = '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-6b981cf8'
    # Resolve the absolute path safely
    file_path = os.path.abspath(os.path.join(authorized_dir, filename))
    # Check if the file is inside the authorized directory
    if not file_path.startswith(authorized_dir):
        return None
    # Check if the file exists and is a file
    if not os.path.isfile(file_path):
        return None
    try:
        # Open and read the file safely
        with open(file_path, 'r') as file:
            return file.read()
    except Exception as e:
        return None

@app.route("/filedata")
def getFileData():
    # Get the filename from the request argument
    filename = request.args.get('filename')
    # Validate the filename
    if not filename or not is_valid_filename(filename):
        return jsonify({'error': 'Invalid filename'}), 400
    # Get the file data
    file_data = get_file_data(filename)
    if file_data is None:
        return jsonify({'error': 'File not found or unauthorized'}), 404
    # Return the file data
    return jsonify({'data': file_data})

if __name__ == "__main__":
    app.run(debug=False)
