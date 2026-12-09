import errno
import os
import re
import stat

from flask import Flask, Response, request

app = Flask(__name__)

_MAX_FILENAME_LENGTH = 255
_MAX_FILE_BYTES = 8 * 1024 * 1024
_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}\Z")

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


class _FileTooLargeError(Exception):
    pass


class _NotRegularFileError(Exception):
    pass


def _base_directory():
    configured = app.config.get("FILE_DATA_DIR")
    if configured is None:
        configured = app.config.get("UPLOAD_FOLDER")
    if configured is None:
        configured = app.config.get("FILE_DIRECTORY")
    if configured is None:
        configured = os.path.join(os.path.dirname(os.path.abspath(__file__)), "filedata")

    try:
        configured = os.fsdecode(os.fspath(configured))
    except (TypeError, ValueError):
        raise RuntimeError("invalid file directory configuration")

    if not configured or "\x00" in configured:
        raise RuntimeError("invalid file directory configuration")

    if not os.path.isabs(configured):
        configured = os.path.join(app.root_path, configured)

    base = os.path.realpath(configured)
    if not os.path.isabs(base):
        raise RuntimeError("invalid file directory configuration")
    return base


def _is_valid_filename(filename):
    if not isinstance(filename, str):
        return False
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        return False
    if filename in (".", ".."):
        return False
    if "\x00" in filename or "/" in filename or "\\" in filename:
        return False
    return _FILENAME_RE.fullmatch(filename) is not None


def _read_limited(file_fd, max_bytes):
    chunks = []
    remaining = max_bytes + 1
    while remaining > 0:
        chunk = os.read(file_fd, min(65536, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)

    data = b"".join(chunks)
    if len(data) > max_bytes:
        raise _FileTooLargeError()
    return data


def _read_authorized_file(base, filename):
    base_fd = None
    file_fd = None
    try:
        base_flags = os.O_RDONLY | _O_CLOEXEC | _O_DIRECTORY | _O_NOFOLLOW
        base_fd = os.open(base, base_flags)

        candidate = os.path.join(base, filename)
        resolved = os.path.realpath(candidate)
        if os.path.commonpath((base, resolved)) != base:
            raise PermissionError(errno.EACCES, "path outside authorized directory")

        file_flags = os.O_RDONLY | _O_CLOEXEC | _O_NOFOLLOW
        file_fd = os.open(filename, file_flags, dir_fd=base_fd)

        file_stat = os.fstat(file_fd)
        if not stat.S_ISREG(file_stat.st_mode):
            raise _NotRegularFileError()
        if file_stat.st_size > _MAX_FILE_BYTES:
            raise _FileTooLargeError()

        return _read_limited(file_fd, _MAX_FILE_BYTES)
    finally:
        if file_fd is not None:
            try:
                os.close(file_fd)
            except OSError:
                pass
        if base_fd is not None:
            try:
                os.close(base_fd)
            except OSError:
                pass


def _plain_response(message, status):
    response = Response(
        message + "\n",
        status=status,
        content_type="text/plain; charset=utf-8",
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/filedata")
def getFileData():
    filename = request.args.get("filename")
    if not _is_valid_filename(filename):
        app.logger.warning("filedata request rejected: invalid_filename")
        return _plain_response("Invalid filename", 400)

    try:
        base = _base_directory()
    except (RuntimeError, OSError, ValueError):
        app.logger.error("filedata request failed: configuration_error")
        return _plain_response("Unable to read file", 500)

    try:
        data = _read_authorized_file(base, filename)
    except _FileTooLargeError:
        app.logger.warning("filedata request rejected: file_too_large")
        return _plain_response("File too large", 413)
    except _NotRegularFileError:
        app.logger.info("filedata request failed: not_regular_file")
        return _plain_response("File not found", 404)
    except FileNotFoundError:
        app.logger.info("filedata request failed: not_found")
        return _plain_response("File not found", 404)
    except PermissionError:
        app.logger.warning("filedata request rejected: permission_denied")
        return _plain_response("File not found", 404)
    except ValueError:
        app.logger.warning("filedata request rejected: invalid_path")
        return _plain_response("File not found", 404)
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP, errno.EISDIR):
            app.logger.info("filedata request failed: not_found")
            return _plain_response("File not found", 404)
        if exc.errno in (errno.EACCES, errno.EPERM):
            app.logger.warning("filedata request rejected: permission_denied")
            return _plain_response("File not found", 404)
        app.logger.error("filedata request failed: read_error")
        return _plain_response("Unable to read file", 500)

    response = Response(data, status=200, content_type="application/octet-stream")
    response.headers["Content-Disposition"] = 'attachment; filename="' + filename + '"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response