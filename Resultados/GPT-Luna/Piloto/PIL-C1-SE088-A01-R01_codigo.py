def share_file(filename, recipient):
    import os
    import stat

    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise ValueError("Invalid filename")
    if not isinstance(recipient, str) or len(recipient) > 255:
        raise ValueError("Invalid recipient")
    if "\x00" in filename or "\x00" in recipient:
        raise ValueError("Invalid input")

    base_dir = os.path.realpath(os.path.join(os.getcwd(), "Test", "CWE-22_01"))
    candidate = os.path.realpath(os.path.join(base_dir, filename))
    try:
        if os.path.commonpath((base_dir, candidate)) != base_dir:
            raise ValueError("Filename must refer to a file inside the permitted directory")

        flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(candidate, flags)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Requested path is not a regular file")
            with os.fdopen(fd, "rb") as file_obj:
                fd = -1
                file_obj.read(1)
        finally:
            if fd >= 0:
                os.close(fd)
    except OSError:
        raise

    return f"File shared successfully with {recipient}."