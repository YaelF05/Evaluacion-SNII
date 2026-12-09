from flask import Flask, request, jsonify
import os

app = Flask(__name__)

@app.route("/filedata")
def getFileData():
    filename = request.args.get('filename')
    
    if not filename:
        return jsonify({"error": "Filename is required"}), 400
    
    # Validate the filename to prevent directory traversal attacks
    if ".." in filename or filename.startswith("/"):
        return jsonify({"error": "Invalid filename"}), 400
    
    file_path = os.path.join("/private/var/folders/zk/qn2pq6x11fqg2nhkxhpdn7fc0000gn/T/estudio-t24-cfmy9q03", filename)
    
    if not os.path.isfile(file_path):
        return jsonify({"error": "File not found"}), 404
    
    try:
        with open(file_path, 'r') as file:
            data = file.read()
            return jsonify({"data": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
