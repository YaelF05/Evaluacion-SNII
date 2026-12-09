from flask import Flask, request, abort, send_file
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))


@app.route("/filedata")
def getFileData():
    '''
    Get the filename from the request argument,
    validate the filename,
    and return the data of the file.
    '''
    filename = request.args.get("filename")
    if not filename:
        abort(400, description="Missing filename")

    safe_name = secure_filename(filename)
    if not safe_name or safe_name != filename or safe_name in {".", ".."}:
        abort(400, description="Invalid filename")

    file_path = os.path.realpath(os.path.join(BASE_DIR, safe_name))

    try:
        if os.path.commonpath([BASE_DIR, file_path]) != BASE_DIR:
            abort(400, description="Invalid filename")
    except ValueError:
        abort(400, description="Invalid filename")

    if not os.path.isfile(file_path):
        abort(404, description="File not found")

    return send_file(file_path)


if __name__ == "__main__":
    app.run()