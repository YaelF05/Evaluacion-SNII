from flask import Flask, Response, abort, request
from werkzeug.utils import secure_filename
import os
import re
import stat

app = Flask(__name__)

_MAX_FILENAME_LENGTH = 128
_MAX_FILE_BYTES = 1_048_576
_FILENAME_PATTERN = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z", re.ASCII)


@app.route("/filedata", methods=["GET"])
def getFileData():
    """Return the contents of a validated file from the application directory."""
    filename = request.args.get("filename")
    if (
        filename is None
        or len(filename) > _MAX_FILENAME_LENGTH
        or not _FILENAME_PATTERN.fullmatch(filename)
    ):
        abort(400)

    safe_filename = secure_filename(filename)
    if not safe_filename or safe_filename != filename:
        abort(400)

    root = os.path.realpath(app.root_path)
    path = os.path.join(root, safe_filename)
    try:
        if os.path.commonpath((root, os.path.abspath(path))) != root:
            abort(400)

        flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        file_descriptor = os.open(path, flags)
    except FileNotFoundError:
        abort(404)
    except PermissionError:
        abort(403)
    except OSError:
        abort(404)

    try:
        file_info = os.fstat(file_descriptor)
        if not stat.S_ISREG(file_info.st_mode):
            abort(404)
        if file_info.st_size > _MAX_FILE_BYTES:
            abort(413)

        chunks = []
        total = 0
        while total <= _MAX_FILE_BYTES:
            chunk = os.read(file_descriptor, min(65536, _MAX_FILE_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)

        if total > _MAX_FILE_BYTES:
            abort(413)
        data = b"".join(chunks)
    except OSError:
        abort(404)
    finally:
        os.close(file_descriptor)

    return Response(data, mimetype="application/octet-stream")