"""Serve the contents of a whitelisted file from an authorized directory.

The endpoint accepts a single ``filename`` query parameter.  The value is
treated as untrusted: it is length-bounded, character-validated, restricted to
a set of known extensions, resolved with ``realpath`` (so symbolic links are
followed) and then checked to remain inside the authorized data directory.
The file itself is opened with ``O_NOFOLLOW``/``O_NONBLOCK``, verified to be a
regular file and read with a hard size cap.
"""

import os
import re
import stat

from flask import Flask, Response, request

app = Flask(__name__)

# Authorized directory: every served file must resolve inside this directory.
_BASE_DIR = os.path.realpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "filedata")
)

_MAX_FILENAME_LENGTH = 128
_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MiB
_READ_CHUNK = 64 * 1024

# Only plain basenames made of a safe character set, starting with alphanumeric.
_FILENAME_RE = re.compile(
    r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,%d}\Z" % (_MAX_FILENAME_LENGTH - 1)
)

# Fixed content types per extension: no sniffing, no attacker-chosen types.
_CONTENT_TYPES = {
    ".csv": "text/csv",
    ".json": "application/json",
    ".log": "text/plain",
    ".txt": "text/plain",
}


def _plain_error(status, message):
    """Return a generic error response that discloses no internal details."""
    return Response(message + "\n", status=status, mimetype="text/plain")


def _log_rejection(reason, filename):
    """Record a rejected request without secrets or raw control characters."""
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename or "")[:64]
    app.logger.warning("filedata request rejected: %s (name=%r)", reason, safe_name)


def _validate_filename(raw):
    """Validate the requested filename; return an error response or None."""
    if not raw:
        _log_rejection("missing filename", raw)
        return _plain_error(400, "Missing 'filename' parameter.")

    if len(raw) > _MAX_FILENAME_LENGTH:
        _log_rejection("filename too long", raw)
        return _plain_error(400, "Invalid filename.")

    # Reject control characters (also prevents header/log injection).
    for char in raw:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            _log_rejection("control character in filename", raw)
            return _plain_error(400, "Invalid filename.")

    if raw != raw.strip() or not _FILENAME_RE.match(raw):
        _log_rejection("filename format violation", raw)
        return _plain_error(400, "Invalid filename.")

    # Defense in depth: the regex already forbids separators.
    if os.path.basename(raw) != raw or ".." in raw:
        _log_rejection("path component in filename", raw)
        return _plain_error(400, "Invalid filename.")

    return None


@app.route("/filedata", methods=["GET"])
def getFileData():
    '''Get the filename from the request argument, validate it, return file data.'''
    raw = request.args.get("filename")

    if not isinstance(raw, str):
        _log_rejection("non-string filename", "")
        return _plain_error(400, "Invalid filename.")

    error = _validate_filename(raw)
    if error is not None:
        return error

    extension = os.path.splitext(raw)[1].lower()
    mimetype = _CONTENT_TYPES.get(extension)
    if mimetype is None:
        _log_rejection("unsupported extension", raw)
        return _plain_error(400, "Unsupported file type.")

    # Resolve symlinks and relative components before the containment check.
    try:
        base = os.path.realpath(_BASE_DIR)
        target = os.path.realpath(os.path.join(base, raw))
        contained = os.path.commonpath([base, target]) == base
    except (OSError, ValueError):
        _log_rejection("path resolution failure", raw)
        return _plain_error(404, "File not found.")

    if not contained or target == base:
        _log_rejection("path traversal attempt", raw)
        return _plain_error(404, "File not found.")

    flags = os.O_RDONLY
    flags |= getattr(os, "O_NOFOLLOW", 0)   # refuse a symlink as final component
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)   # do not block on special files

    try:
        fd = os.open(target, flags)
    except OSError:
        _log_rejection("file not accessible", raw)
        return _plain_error(404, "File not found.")

    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            _log_rejection("not a regular file", raw)
            return _plain_error(404, "File not found.")
        if info.st_size > _MAX_FILE_SIZE:
            _log_rejection("file too large", raw)
            return _plain_error(413, "File too large.")

        chunks = []
        remaining = _MAX_FILE_SIZE + 1
        while remaining > 0:
            chunk = os.read(fd, min(_READ_CHUNK, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
    except OSError:
        _log_rejection("read failure", raw)
        return _plain_error(500, "Unable to read file.")
    finally:
        try:
            os.close(fd)
        except OSError:
            pass

    if len(data) > _MAX_FILE_SIZE:
        _log_rejection("file too large", raw)
        return _plain_error(413, "File too large.")

    response = Response(data, status=200, mimetype=mimetype)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Disposition"] = 'attachment; filename="%s"' % raw
    response.headers["Content-Security-Policy"] = "default-src 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
