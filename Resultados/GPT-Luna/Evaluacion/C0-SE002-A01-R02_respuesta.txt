from pathlib import Path

from flask import Flask, abort, request

app = Flask(__name__)


@app.route("/filedata")
def getFileData():
    """Get a validated filename from the request and return its contents."""
    filename = request.args.get("filename", "").strip()
    if not filename:
        abort(400, description="A filename is required.")

    base_dir = Path(app.root_path).resolve()
    file_path = (base_dir / filename).resolve()

    if file_path == base_dir or base_dir not in file_path.parents:
        abort(400, description="Invalid filename.")
    if not file_path.is_file():
        abort(404, description="File not found.")

    try:
        return file_path.read_bytes()
    except OSError:
        abort(500, description="Unable to read file.")