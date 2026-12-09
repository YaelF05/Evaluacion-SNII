from pathlib import Path
import os
import re
import stat

from flask import Flask, abort, request
from werkzeug.utils import secure_filename

app = Flask(__name__)
DATA_DIR = (Path(__file__).resolve().parent / "data").resolve()
MAX_FILENAME_LENGTH = 255
_MAX_FILE_SIZE = 10 * 1024 * 1024
_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}\Z")


@app.route("/filedata", methods=["GET"])
def getFileData():
    """Validate a requested filename and return its file data."""
    filename = request.args.get("filename")
    if (
        not isinstance(filename, str)
        or len(filename) > MAX_FILENAME_LENGTH
        or not _FILENAME_RE.fullmatch(filename)
        or filename in {".", ".."}
        or secure_filename(filename) != filename
    ):
        abort(400)

    root_fd = -1
    file_fd = -1
    try:
        root = DATA_DIR.resolve(strict=True)
        root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        file_fd = os.open(
            filename,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=root_fd,
        )
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            abort(404)
        with os.fdopen(file_fd, "rb") as handle:
            file_fd = -1
            data = handle.read(_MAX_FILE_SIZE + 1)
        if len(data) > _MAX_FILE_SIZE:
            abort(413)
    except FileNotFoundError:
        abort(404)
    except (OSError, RuntimeError, ValueError):
        abort(404)
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if root_fd >= 0:
            os.close(root_fd)

    return app.response_class(data, mimetype="application/octet-stream")