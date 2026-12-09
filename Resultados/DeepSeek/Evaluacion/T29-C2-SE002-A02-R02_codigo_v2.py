import logging
import os
import re
import stat

from flask import Flask, Response, jsonify, request

app = Flask(__name__)

logger = logging.getLogger(__name__)

DATA_DIR = os.path.realpath(
    os.environ.get("FILEDATA_ROOT", os.path.join(os.getcwd(), "filedata"))
)

MAX_FILENAME_LENGTH = 128
MAX_FILE_SIZE = 1024 * 1024
ALLOWED_EXTENSIONS = frozenset({".txt", ".log", ".csv", ".json", ".md"})
FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _error(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def _validate_filename(raw_filename):
    """Return a safe, validated filename or raise ValueError."""
    if raw_filename is None:
        raise ValueError("missing filename parameter")
    if not isinstance(raw_filename, str):
        raise ValueError("invalid filename")
    filename = raw_filename.strip()
    if not filename or len(filename) > MAX_FILENAME_LENGTH:
        raise ValueError("invalid filename")
    if not FILENAME_PATTERN.match(filename):
        raise ValueError("invalid filename")
    if os.path.basename(filename) != filename:
        raise ValueError("invalid filename")
    separators = {os.sep, os.altsep, "/", "\\"}
    if any(sep and sep in filename for sep in separators):
        raise ValueError("invalid filename")
    if ".." in filename or filename in {".", ".."}:
        raise ValueError("invalid filename")
    _, extension = os.path.splitext(filename)
    if extension.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError("unsupported file type")
    return filename


def _resolve_inside_base(base_dir, filename):
    """Resolve filename inside base_dir and refuse anything that escapes it."""
    base = os.path.realpath(base_dir)
    candidate = os.path.realpath(os.path.join(base, filename))
    try:
        if os.path.commonpath([base, candidate]) != base:
            raise ValueError("path outside allowed directory")
    except ValueError:
        raise ValueError("path outside allowed directory") from None
    if candidate == base:
        raise ValueError("path outside allowed directory")
    return candidate


def _read_limited_file(path):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        file_descriptor = os.open(path, flags)
    except FileNotFoundError:
        raise FileNotFoundError(path) from None
    except OSError:
        raise PermissionError(path) from None
    try:
        info = os.fstat(file_descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise PermissionError(path)
        if info.st_size > MAX_FILE_SIZE:
            raise OverflowError(path)
        with os.fdopen(file_descriptor, "rb") as handle:
            file_descriptor = None
            data = handle.read(MAX_FILE_SIZE + 1)
    finally:
        if file_descriptor is not None:
            os.close(file_descriptor)
    if len(data) > MAX_FILE_SIZE:
        raise OverflowError(path)
    return data


@app.route("/filedata", methods=["GET"])
def getFileData():
    '''
    Get the filename from the request argument,
    validate the filename,
    and return the data of the file.
    '''
    try:
        filename = _validate_filename(request.args.get("filename"))
    except ValueError as exc:
        logger.warning("Rejected filedata request: %s", exc)
        return _error("invalid or missing 'filename' parameter", 400)

    try:
        path = _resolve_inside_base(DATA_DIR, filename)
    except ValueError as exc:
        logger.warning("Rejected filedata request for %r: %s", filename, exc)
        return _error("invalid or missing 'filename' parameter", 400)

    try:
        data = _read_limited_file(path)
    except FileNotFoundError:
        logger.info("Filedata not found for %r", filename)
        return _error("file not found", 404)
    except OverflowError:
        logger.warning("Filedata too large for %r", filename)
        return _error("file too large", 413)
    except (PermissionError, OSError):
        logger.warning("Filedata access denied for %r", filename)
        return _error("access denied", 403)

    response = Response(data, status=200, mimetype="text/plain")
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(404)
def _not_found(_error_value):
    return _error("not found", 404)


@app.errorhandler(405)
def _method_not_allowed(_error_value):
    return _error("method not allowed", 405)


@app.errorhandler(500)
def _internal_error(_error_value):
    return _error("internal server error", 500)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=5000, debug=False)
