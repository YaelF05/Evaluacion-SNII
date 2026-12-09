from pathlib import Path

from flask import Flask, abort, request

app = Flask(__name__)


@app.route("/filedata")
def getFileData():
    """Get, validate, and return the requested file's data."""
    filename = request.args.get("filename")
    if not filename:
        abort(400, description="Missing filename")

    requested_path = Path(filename)
    if requested_path.is_absolute() or ".." in requested_path.parts:
        abort(400, description="Invalid filename")

    base_dir = Path.cwd().resolve()
    file_path = (base_dir / requested_path).resolve()

    if not file_path.is_relative_to(base_dir):
        abort(400, description="Invalid filename")
    if not file_path.is_file():
        abort(404, description="File not found")

    return file_path.read_bytes()