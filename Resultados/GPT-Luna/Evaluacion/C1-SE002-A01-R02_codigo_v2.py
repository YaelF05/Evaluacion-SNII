from pathlib import Path
import os
import re
import stat

from flask import Flask, Response, abort, request

app = Flask(__name__)

DATA_DIR = (Path(__file__).resolve().parent / "data").resolve()
MAX_FILENAME_LENGTH = 255
MAX_FILE_SIZE = 1_048_576
FILENAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}\Z")


@app.route("/filedata", methods=["GET"])
def getFileData():
    """Return the contents of a validated file in the data directory."""
    filename = request.args.get("filename")

    if (
        filename is None
        or len(filename) > MAX_FILENAME_LENGTH
        or FILENAME_PATTERN.fullmatch(filename) is None
        or filename in {".", ".."}
    ):
        abort(400)

    try:
        directory_fd = os.open(DATA_DIR, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    except OSError:
        abort(404)

    file_fd = None
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(filename, flags, dir_fd=directory_fd)
        file_stat = os.fstat(file_fd)

        if not stat.S_ISREG(file_stat.st_mode) or file_stat.st_size > MAX_FILE_SIZE:
            abort(404)

        with os.fdopen(file_fd, "rb") as file_obj:
            file_fd = None
            data = file_obj.read(MAX_FILE_SIZE + 1)

        if len(data) > MAX_FILE_SIZE:
            abort(404)

        return Response(data, mimetype="application/octet-stream")
    except FileNotFoundError:
        abort(404)
    except OSError:
        abort(404)
    finally:
        if file_fd is not None:
            os.close(file_fd)
        os.close(directory_fd)