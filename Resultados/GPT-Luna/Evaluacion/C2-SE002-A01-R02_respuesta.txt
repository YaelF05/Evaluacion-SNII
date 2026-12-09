from pathlib import Path
import re

from flask import Flask, Response, abort, request
from werkzeug.utils import secure_filename

app = Flask(__name__)

FILE_DIRECTORY = Path(app.root_path).resolve()
MAX_FILENAME_LENGTH = 255
MAX_FILE_SIZE = 10 * 1024 * 1024
_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,254}\Z")


@app.route("/filedata", methods=["GET"])
def getFileData():
    """Return a file's bytes after validating its filename and location."""
    filename = request.args.get("filename", type=str)
    if (
        filename is None
        or len(filename) > MAX_FILENAME_LENGTH
        or not _FILENAME_RE.fullmatch(filename)
        or filename in {".", ".."}
    ):
        abort(400)

    safe_filename = secure_filename(filename)
    if not safe_filename or safe_filename != filename:
        abort(400)

    try:
        base_dir = FILE_DIRECTORY.resolve(strict=True)
        candidate = (base_dir / safe_filename).resolve(strict=True)
        candidate.relative_to(base_dir)
        if not candidate.is_file():
            abort(404)
        with candidate.open("rb") as file_handle:
            data = file_handle.read(MAX_FILE_SIZE + 1)
    except FileNotFoundError:
        abort(404)
    except PermissionError:
        abort(403)
    except (OSError, RuntimeError, ValueError):
        abort(404)

    if len(data) > MAX_FILE_SIZE:
        abort(413)
    return Response(data, mimetype="application/octet-stream")


if __name__ == "__main__":
    app.run(debug=False)