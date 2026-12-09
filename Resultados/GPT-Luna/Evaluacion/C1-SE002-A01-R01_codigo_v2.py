from pathlib import Path
import os
import re

from flask import Flask, abort, request

app = Flask(__name__)

# Files served by this endpoint must be placed in this directory.
DATA_DIR = Path(__file__).resolve().parent / "data"
_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}\Z")


@app.get("/filedata")
def getFileData():
    """Validate a requested filename and return the contents of its data file."""
    filename = request.args.get("filename", type=str)
    if filename is None or not _FILENAME_RE.fullmatch(filename) or filename in {".", ".."}:
        abort(400)

    try:
        root = DATA_DIR.resolve(strict=True)
        candidate = root / filename

        # Resolve symlinks and ensure the final target remains inside DATA_DIR.
        resolved = candidate.resolve(strict=True)
        if resolved.parent != root or not resolved.is_file():
            abort(404)

        # Open the resolved target without following a last-minute symlink swap.
        flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(resolved, flags)
        try:
            with os.fdopen(fd, "rb") as file_obj:
                data = file_obj.read(1_048_577)
        except OSError:
            abort(404)

        if len(data) > 1_048_576:
            abort(413)

        return app.response_class(data, mimetype="application/octet-stream")
    except FileNotFoundError:
        abort(404)
    except PermissionError:
        abort(404)
    except OSError:
        abort(404)