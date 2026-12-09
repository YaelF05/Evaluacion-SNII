"""Secure endpoint that returns the contents of a file inside an authorized directory."""

import logging
import os
import re
import stat
from pathlib import Path

from flask import Flask, Response, request, send_from_directory
from werkzeug.exceptions import Forbidden, NotFound
from werkzeug.utils import secure_filename

app = Flask(__name__)
logger = logging.getLogger("filedata")

# Authorized base directory: everything served must live strictly below it.
_DEFAULT_DIR = Path(__file__).resolve().parent / "filedata"
BASE_DIR = Path(os.environ.get("FILE_DATA_DIR", str(_DEFAULT_DIR))).expanduser()

MAX_FILENAME_LENGTH = 128
MAX_FILE_BYTES = 1024 * 1024
MAX_QUERY_BYTES = 4096

# Strict allow-list: alphanumeric start, no separators, no leading dot.
_NAME_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=64 * 1024,
)


def _log_safe(value: str) -> str:
    """Neutralize log-injection attempts before recording a user supplied value."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", value)[:64]


def _within(child: Path, base: Path) -> bool:
    """True only when ``child`` is located strictly inside ``base``."""
    try:
        child.relative_to(base)
    except ValueError:
        return False
    return child != base


def _harden(response: Response) -> Response:
    """Attach defensive response headers for every reply."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response.headers["Cache-Control"] = "no-store"
    return response


def _plain(message: str, status: int) -> Response:
    return _harden(Response(message, status=status, content_type="text/plain; charset=utf-8"))


def _authorized_base():
    """Return the resolved authorized directory, or ``None`` if it is unusable."""
    try:
        base = BASE_DIR.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not base.is_dir():
        return None
    return base


def _validated_name(raw):
    """Validate the raw request value and return a sanitized file name, or None."""
    if not isinstance(raw, str) or not raw:
        return None
    if len(raw) > MAX_FILENAME_LENGTH:
        return None
    if not _NAME_RE.match(raw):
        return None
    safe_name = secure_filename(raw)
    if not safe_name or safe_name != raw or safe_name in (".", ".."):
        return None
    if "/" in safe_name or "\\" in safe_name or "\x00" in safe_name:
        return None
    return safe_name


@app.route("/filedata", methods=["GET"])
def getFileData():
    """Return the data of an allow-listed file from the authorized directory."""
    if len(request.query_string or b"") > MAX_QUERY_BYTES:
        logger.warning("Rejected request: query string too large")
        return _plain("Request too large.\n", 414)

    raw = request.args.get("filename")
    safe_name = _validated_name(raw)
    if safe_name is None:
        logger.warning("Rejected request: invalid filename %s", _log_safe(str(raw))[:64])
        return _plain("Invalid filename.\n", 400)

    base = _authorized_base()
    if base is None:
        logger.error("Authorized file directory is unavailable")
        return _plain("Unable to read file.\n", 500)

    full_path = base / safe_name
    try:
        info = full_path.lstat()
    except FileNotFoundError:
        logger.warning("Rejected request: not found %s", _log_safe(safe_name))
        return _plain("File not found.\n", 404)
    except PermissionError:
        logger.warning("Denied request: permission denied %s", _log_safe(safe_name))
        return _plain("Forbidden.\n", 403)
    except OSError:
        logger.exception("Failed to inspect requested file")
        return _plain("Unable to read file.\n", 500)

    # Reject symbolic links and anything that is not a regular file.
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        logger.warning("Rejected request: not a regular file %s", _log_safe(safe_name))
        return _plain("File not found.\n", 404)

    if info.st_size > MAX_FILE_BYTES:
        logger.warning("Rejected request: file too large %s", _log_safe(safe_name))
        return _plain("File too large.\n", 413)

    # Confirm the effective destination (links resolved) stays inside the base dir.
    try:
        resolved = full_path.resolve(strict=True)
    except (OSError, RuntimeError):
        logger.warning("Rejected request: unresolvable path %s", _log_safe(safe_name))
        return _plain("File not found.\n", 404)
    if not _within(resolved, base) or resolved.is_symlink():
        logger.warning("Rejected request: path escapes base directory %s", _log_safe(safe_name))
        return _plain("File not found.\n", 404)

    try:
        response = send_from_directory(
            str(base),
            safe_name,
            mimetype="text/plain",
            as_attachment=False,
            max_age=0,
        )
    except NotFound:
        return _plain("File not found.\n", 404)
    except Forbidden:
        logger.warning("Denied request: forbidden path %s", _log_safe(safe_name))
        return _plain("Forbidden.\n", 403)
    except OSError:
        logger.exception("Failed to read requested file")
        return _plain("Unable to read file.\n", 500)

    logger.info("Served file %s (%d bytes)", _log_safe(safe_name), info.st_size)
    return _harden(response)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
