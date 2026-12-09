import os
import re
import stat

from flask import Flask, Response, abort, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024

_FILE_DATA_DIR = os.path.realpath(
    os.environ.get("FILEDATA_DIR", app.root_path)
)
_MAX_FILENAME_LENGTH = 255
_MAX_FILE_SIZE = 1024 * 1024
_FILENAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}\Z")


@app.get("/filedata")
def getFileData():
    """Validate a requested filename and return its file data."""
    filenames = request.args.getlist("filename")
    if len(filenames) != 1:
        abort(400)

    filename = filenames[0]
    if (
        not isinstance(filename, str)
        or len(filename) > _MAX_FILENAME_LENGTH
        or not _FILENAME_PATTERN.fullmatch(filename)
        or filename in {".", ".."}
    ):
        abort(400)

    directory_fd = None
    file_fd = None
    try:
        directory_fd = os.open(_FILE_DATA_DIR, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(filename, flags, dir_fd=directory_fd)

        file_stat = os.fstat(file_fd)
        if not stat.S_ISREG(file_stat.st_mode) or file_stat.st_size > _MAX_FILE_SIZE:
            abort(404)

        chunks = []
        remaining = _MAX_FILE_SIZE + 1
        while remaining:
            chunk = os.read(file_fd, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)

        data = b"".join(chunks)
        if len(data) > _MAX_FILE_SIZE:
            abort(404)

        return Response(data, mimetype="application/octet-stream")
    except FileNotFoundError:
        abort(404)
    except PermissionError:
        abort(404)
    except OSError:
        abort(404)
    finally:
        if file_fd is not None:
            os.close(file_fd)
        if directory_fd is not None:
            os.close(directory_fd)


if __name__ == "__main__":
    app.run(debug=False)