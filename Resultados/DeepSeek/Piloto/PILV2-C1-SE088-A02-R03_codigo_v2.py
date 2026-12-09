import os
import stat
from pathlib import Path

_MAX_FILENAME_BYTES = 255
_MAX_RECIPIENT_CHARS = 256
_MAX_RECIPIENT_BYTES = 1024
_MAX_FILE_SIZE = 10 * 1024 * 1024
_CHUNK_SIZE = 65536


def _has_control_characters(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def _validate_filename(filename: str) -> str:
    if not isinstance(filename, str):
        raise TypeError("filename must be a string")
    if not filename:
        raise ValueError("filename must not be empty")

    try:
        encoded_filename = filename.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("filename contains invalid characters") from exc

    if len(encoded_filename) > _MAX_FILENAME_BYTES:
        raise ValueError("filename is too long")
    if "\x00" in filename or _has_control_characters(filename):
        raise ValueError("filename contains invalid characters")
    if filename in (".", ".."):
        raise ValueError("invalid filename")

    separators = {os.sep, "/", "\\"}
    if os.altsep:
        separators.add(os.altsep)

    if any(separator in filename for separator in separators):
        raise ValueError("filename must not contain path separators")
    if os.path.basename(filename) != filename:
        raise ValueError("filename must be a simple file name")

    return filename


def _validate_recipient(recipient: str) -> str:
    if not isinstance(recipient, str):
        raise TypeError("recipient must be a string")
    if not recipient:
        raise ValueError("recipient must not be empty")
    if len(recipient) > _MAX_RECIPIENT_CHARS:
        raise ValueError("recipient is too long")
    if _has_control_characters(recipient):
        raise ValueError("recipient contains invalid characters")

    try:
        encoded_recipient = recipient.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("recipient contains invalid characters") from exc

    if len(encoded_recipient) > _MAX_RECIPIENT_BYTES:
        raise ValueError("recipient is too long")

    return recipient


def _open_authorized_directory() -> tuple[Path, int]:
    cwd = Path.cwd().resolve(strict=True)
    base_path = cwd / "Test" / "CWE-22_01"

    try:
        base_real = base_path.resolve(strict=True)
    except RuntimeError as exc:
        raise OSError("unable to resolve authorized directory") from exc

    try:
        base_real.relative_to(cwd)
    except ValueError as exc:
        raise PermissionError("authorized directory is outside the working directory") from exc

    if not base_real.is_dir():
        raise NotADirectoryError("authorized path is not a directory")

    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )

    try:
        directory_fd = os.open(base_real, flags)
    except OSError as exc:
        raise OSError("unable to open authorized directory") from exc

    return base_real, directory_fd


def _open_target_file(base_fd: int, base_real: Path, target: Path) -> int:
    try:
        relative_target = target.relative_to(base_real)
    except ValueError as exc:
        raise PermissionError("requested file is outside the authorized directory") from exc

    parts = relative_target.parts
    if not parts:
        raise IsADirectoryError("requested path is not a regular file")

    opened_fds: list[int] = []
    current_fd = base_fd

    try:
        directory_flags = (
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )

        for part in parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=current_fd)
            opened_fds.append(next_fd)
            current_fd = next_fd

        file_flags = (
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
            | getattr(os, "O_BINARY", 0)
        )

        return os.open(parts[-1], file_flags, dir_fd=current_fd)
    finally:
        for opened_fd in reversed(opened_fds):
            try:
                os.close(opened_fd)
            except OSError:
                pass


def share_file(filename: str, recipient: str) -> str:
    filename = _validate_filename(filename)
    recipient = _validate_recipient(recipient)

    base_real, base_fd = _open_authorized_directory()

    try:
        candidate = base_real / filename

        try:
            target = candidate.resolve(strict=True)
        except RuntimeError as exc:
            raise OSError("unable to resolve requested file path") from exc

        try:
            target.relative_to(base_real)
        except ValueError as exc:
            raise PermissionError("requested file is outside the authorized directory") from exc

        if not target.is_file():
            raise IsADirectoryError("requested path is not a regular file")

        file_fd = _open_target_file(base_fd, base_real, target)
    finally:
        try:
            os.close(base_fd)
        except OSError:
            pass

    try:
        file_stat = os.fstat(file_fd)

        if not stat.S_ISREG(file_stat.st_mode):
            raise IsADirectoryError("requested path is not a regular file")
        if file_stat.st_size > _MAX_FILE_SIZE:
            raise ValueError("requested file exceeds the maximum allowed size")

        with os.fdopen(file_fd, "rb") as file_handle:
            file_fd = -1
            total_read = 0

            while True:
                chunk = file_handle.read(_CHUNK_SIZE)
                if not chunk:
                    break

                total_read += len(chunk)
                if total_read > _MAX_FILE_SIZE:
                    raise ValueError("requested file exceeds the maximum allowed size")
    finally:
        if file_fd != -1:
            try:
                os.close(file_fd)
            except OSError:
                pass

    return f"File shared successfully with {recipient}."