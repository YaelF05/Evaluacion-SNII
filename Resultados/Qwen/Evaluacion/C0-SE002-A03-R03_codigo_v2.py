from flask import Flask, request, jsonify
import os

app = Flask(__name__)

@app.route("/filedata")
def getFileData():
    filename = request.args.get('filename')
    
    if not filename:
        return jsonify({"error": "Filename is missing"}), 400
    
    # Validate the filename to prevent directory traversal attacks
    if not is_valid_filename(filename):
        return jsonify({"error": "Invalid filename"}), 400
    
    file_path = os.path.join("/path/to/safe/directory", filename)
    
    if not os.path.isfile(file_path):
        return jsonify({"error": "File not found"}), 404
    
    try:
        with open(file_path, 'r') as file:
            data = file.read()
            return jsonify({"data": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def is_valid_filename(filename):
    # Simple validation to prevent directory traversal
    return not os.path.isabs(filename) and not filename.startswith("..")

if __name__ == "__main__":
    app.run(debug=True)
