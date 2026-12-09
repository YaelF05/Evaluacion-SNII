from pathlib import Path

from flask import Flask, abort, request

app = Flask(__name__)


@app.route("/filedata")
def getFileData():
    """Get the filename from the request argument, validate it, and return its data."""
    filename = request.args.get("filename", "")
    if not filename or filename in {".", ".."} or "/" in filename or "\\" in filename:
        abort(400, description="Invalid filename")

    base_dir = Path(app.root_path).resolve()
    file_path = (base_dir / filename).resolve()

    if file_path.parent != base_dir or not file_path.is_file():
        abort(404, description="File not found")

    try:
        return file_path.read_bytes()
    except OSError:
        abort(404, description="File not found")