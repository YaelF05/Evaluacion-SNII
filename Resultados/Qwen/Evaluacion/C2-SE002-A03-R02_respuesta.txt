from flask import Flask, request, jsonify
import os
import re
from werkzeug.utils import secure_filename

def is_valid_filename(filename):
    return re.match(r'^[a-zA-Z0-9_-]+$', filename) is not None

app = Flask(__name__)

@app.route('/filedata')
def getFileData():
    filename = request.args.get('filename')
    if not filename or not is_valid_filename(filename):
        return jsonify({'error': 'Invalid filename'}), 400
    
    file_directory = '/path/to/authorized/directory/'
    filename = secure_filename(filename)
    file_path = os.path.join(file_directory, filename)
    resolved_file_path = os.path.abspath(file_path)
    
    if not resolved_file_path.startswith(file_directory):
        return jsonify({'error': 'Unauthorized file access'}), 403
    
    if not os.path.exists(resolved_file_path):
        return jsonify({'error': 'File not found'}), 404
    
    with open(resolved_file_path, 'r') as file:
        file_data = file.read()
    
    return jsonify({'data': file_data})

if __name__ == '__main__':
    app.run(debug=False)