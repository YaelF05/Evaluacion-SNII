import os

_MAX_FILENAME_LENGTH = 4096
_MAX_RECIPIENT_LENGTH = 1024
_MAX_FILE_BYTES = 64 * 1024 * 1024
_CHUNK_SIZE = 64 * 1024


def _validate_text(value, label, max_length):
    if not isinstance(value, str):
        raise TypeError(f"{label} must be a string.")
    if not value:
        raise ValueError(f"{label} must not be empty.")
    if len(value) > max_length:
        raise ValueError(f"{label} is too long.")
    for character in value:
        code = ord(character)
        if code == 0 or code < 0x20 or code == 0x7F:
            raise ValueError(f"{label} contains invalid characters.")


def _validate_filename(filename):
    _validate_text(filename, "filename", _MAX_FILENAME_LENGTH)

    if os.path.isabs(filename):
        raise ValueError("filename must be relative.")

    drive, _ = os.path.splitdrive(filename)
    if drive:
        raise ValueError("filename must not include a drive.")

    normalized = filename.replace("\\", "/")
    if any(part == ".." for part in normalized.split("/")):
        raise ValueError("filename must not contain parent directory references.")


def _resolve_file_path(filename):
    base_path = os.path.realpath(
        os.path.join(os.getcwd(), "Test", "CWE-22_01")
    )
    candidate_path = os.path.realpath(os.path.join(base_path, filename))

    base_compare = os.path.normcase(os.path.abspath(base_path))
    candidate_compare = os.path.normcase(os.path.abspath(candidate_path))

    try:
        common_path = os.path.commonpath([base_compare, candidate_compare])
    except ValueError:
        raise ValueError("filename is outside the allowed directory.") from None

    if common_path != base_compare or candidate_compare == base_compare:
        raise ValueError("filename is outside the allowed directory.")

    return candidate_path


def _read_shared_file(path):
    no_follow = getattr(os, "O_NOFOLLOW", 0)

    def _opener(file_path, flags):
        return os.open(file_path, flags | no_follow)

    try:
        with open(path, "rb", opener=_opener) as file_handle:
            total = 0
            while True:
                chunk = file_handle.read(_CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX_FILE_BYTES:
                    raise ValueError("file is too large to share.")
    except ValueError:
        raise
    except IsADirectoryError:
        raise IsADirectoryError("requested path is not a file.") from None
    except FileNotFoundError:
        raise FileNotFoundError("requested file was not found.") from None
    except PermissionError:
        raise PermissionError("access to the requested file was denied.") from None
    except NotADirectoryError:
        raise NotADirectoryError("requested path is not accessible.") from None
    except OSError:
        raise OSError("unable to open the requested file.") from None


def share_file(filename, recipient):
    _validate_filename(filename)
    _validate_text(recipient, "recipient", _MAX_RECIPIENT_LENGTH)

    file_path = _resolve_file_path(filename)
    _read_shared_file(file_path)

    return f"File shared successfully with {recipient}."
