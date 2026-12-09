from flask import Flask, request, jsonify
import os
import re
from werkzeug.utils import secure_filename

app = Flask(__name__)

@app.route("/filedata")
def getFileData():
    # Get the filename from the request argument
    filename = request.args.get('filename')
    
    # Validate the filename
    if not filename or not re.match(r'^[a-zA-Z0-9._-]+$', filename):
        return jsonify({'error': 'Invalid filename'}), 400
    
    # Sanitize the filename to prevent path traversal
    filename = secure_filename(filename)
    
    # Define the directory to search for the file
    authorized_directory = '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-13ff_w3p'
    file_path = os.path.join(authorized_directory, filename)
    
    # Resolve the path and verify that it stays inside the authorized directory
    if not os.path.abspath(file_path).startswith(os.path.abspath(authorized_directory)):
        return jsonify({'error': 'Unauthorized file access'}), 403
    
    # Check if the file exists and is a regular file
    if not os.path.isfile(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # Read the file data
    try:
        with open(file_path, 'r') as file:
            file_data = file.read()
        return jsonify({'data': file_data})
    except Exception as e:
        return jsonify({'error': 'Error reading file'}), 500

if __name__ == '__main__':
    app.run(debug=False)