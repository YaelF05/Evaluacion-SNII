from flask import Flask, request, abort
import os
import re
from werkzeug.utils import secure_filename

app = Flask(__name__)

AUTHORIZED_DIR = '/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-836dani5'

@app.route('/filedata')
def getFileData():
    filename = request.args.get('filename')
    
    if not filename:
        abort(400, description='Filename is required')
    
    # Validate filename format
    if not re.match(r'^[a-zA-Z0-9._-]+$', filename):
        abort(400, description='Invalid filename format')
    
    # Sanitize the filename
    filename = secure_filename(filename)
    
    # Resolve the full path securely
    full_path = os.path.join(AUTHORIZED_DIR, filename)
    if not full_path.startswith(AUTHORIZED_DIR):
        abort(403, description='Access denied')
    
    # Check if the file exists
    if not os.path.isfile(full_path):
        abort(404, description='File not found')
    
    # Read the file data
    try:
        with open(full_path, 'rb') as file:
            file_data = file.read()
    except IOError as e:
        abort(500, description='Error reading file')
    
    return file_data
