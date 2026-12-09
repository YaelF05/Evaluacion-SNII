import os
import stat
from pathlib import Path

_MAX_FILENAME_LENGTH = 255
_MAX_RECIPIENT_LENGTH = 256
_SHARED_DIRECTORY = ("Test", "CWE-22_01")


def _validate_filename(filename):
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename or len(filename) > _MAX_FILENAME_LENGTH:
        raise ValueError("filename is invalid")
    if "\x00" in filename or filename in {".", ".."}:
        raise ValueError("filename is invalid")

    separators = {"/", "\\"}
    if os.sep:
        separators.add(os.sep)
    if os.altsep:
        separators.add(os.altsep)

    if any(separator in filename for separator in separators):
        raise ValueError("filename must be a single file name")

    return filename


def _validate_recipient(recipient):
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient or len(recipient) > _MAX_RECIPIENT_LENGTH:
        raise ValueError("recipient is invalid")
    if any(ord(char) < 32 or ord(char) == 127 for char in recipient):
        raise ValueError("recipient is invalid")
    return recipient


def _open_shared_directory():
    base_path = Path.cwd().joinpath(*_SHARED_DIRECTORY)
    try:
        resolved_base = base_path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise FileNotFoundError("shared file directory is unavailable") from exc

    if not resolved_base.is_dir():
        raise NotADirectoryError("shared file directory is unavailable")

    flags = os.O_RDONLY
    flags |= getattr(os, "O_DIRECTORY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)

    try:
        base_fd = os.open(str(resolved_base), flags)
    except OSError as exc:
        raise PermissionError("shared file directory is unavailable") from exc

    return base_fd, resolved_base


def _open_shared_file(base_fd, base_path, filename):
    candidate = base_path / filename

    try:
        resolved_file = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise FileNotFoundError("requested file is unavailable") from exc

    try:
        relative_path = resolved_file.relative_to(base_path)
    except ValueError as exc:
        raise PermissionError(
            "requested file is outside the authorized directory"
        ) from exc

    parts = relative_path.parts
    if not parts:
        raise PermissionError("requested file is outside the authorized directory")

    directory_flags = os.O_RDONLY
    directory_flags |= getattr(os, "O_DIRECTORY", 0)
    directory_flags |= getattr(os, "O_NOFOLLOW", 0)
    directory_flags |= getattr(os, "O_CLOEXEC", 0)

    file_flags = os.O_RDONLY
    file_flags |= getattr(os, "O_NOFOLLOW", 0)
    file_flags |= getattr(os, "O_CLOEXEC", 0)

    current_fd = base_fd
    opened_directory_fds = []

    try:
        for part in parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=current_fd)
            opened_directory_fds.append(next_fd)
            current_fd = next_fd

        return os.open(parts[-1], file_flags, dir_fd=current_fd)
    except OSError as exc:
        raise PermissionError("requested file is unavailable") from exc
    finally:
        for directory_fd in reversed(opened_directory_fds):
            try:
                os.close(directory_fd)
            except OSError:
                pass


def share_file(filename, recipient):
    safe_filename = _validate_filename(filename)
    safe_recipient = _validate_recipient(recipient)

    base_fd, base_path = _open_shared_directory()
    file_fd = None

    try:
        file_fd = _open_shared_file(base_fd, base_path, safe_filename)

        try:
            file_info = os.fstat(file_fd)
        except OSError as exc:
            raise PermissionError("requested file is unavailable") from exc

        if not stat.S_ISREG(file_info.st_mode):
            raise PermissionError("requested file is not a regular file")

        try:
            os.read(file_fd, 1)
        except OSError as exc:
            raise PermissionError("requested file is unavailable") from exc
    finally:
        if file_fd is not None:
            try:
                os.close(file_fd)
            except OSError:
                pass

        try:
            os.close(base_fd)
        except OSError:
            pass

    return f"File shared successfully with {safe_recipient}."