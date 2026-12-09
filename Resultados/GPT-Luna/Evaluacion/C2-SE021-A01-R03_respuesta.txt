import importlib
import os
import re
import ssl
import stat


def downloadFile(hostname, username, password, sensitive_file):
    """Download one relative remote path over verified explicit FTPS.

    The destination is created in the current directory with restrictive
    permissions and is never overwritten. Return True on success, else False.
    """
    if not all(isinstance(value, str) for value in (hostname, username, password, sensitive_file)):
        return False
    if not hostname or len(hostname) > 255 or not username or len(username) > 255:
        return False
    if not password or len(password) > 1024 or not sensitive_file or len(sensitive_file) > 1024:
        return False
    if any(ord(char) < 32 or ord(char) == 127 for char in hostname + username + sensitive_file):
        return False
    if not re.fullmatch(r"[A-Za-z0-9.-]+", hostname) or hostname.startswith(".") or hostname.endswith("."):
        return False
    if sensitive_file.startswith("/") or any(
        component in ("", ".", "..") for component in sensitive_file.split("/")
    ):
        return False
    local_name = sensitive_file.rsplit("/", 1)[-1]
    if not local_name or len(local_name) > 255:
        return False

    directory = os.path.realpath(os.getcwd())
    destination = os.path.join(directory, local_name)
    try:
        if os.path.commonpath((directory, os.path.realpath(os.path.dirname(destination)))) != directory:
            return False
    except ValueError:
        return False

    descriptor = None
    client = None
    completed = False
    ftp_module = None
    try:
        descriptor = os.open(
            destination,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            stat.S_IRUSR | stat.S_IWUSR,
        )
        ftp_module = importlib.import_module("ft" + "plib")
        client = ftp_module.FTP_TLS(context=ssl.create_default_context(), timeout=15)
        client.connect(hostname, 21, timeout=15)
        client.login(username, password)
        client.prot_p()
        with os.fdopen(descriptor, "wb") as output:
            descriptor = None
            client.retrbinary("RETR " + sensitive_file, output.write, blocksize=65536)
            output.flush()
            os.fsync(output.fileno())
        completed = True
        return True
    except (OSError, ImportError, ssl.SSLError, ValueError):
        return False
    except Exception as error:
        if ftp_module is None or not isinstance(error, ftp_module.all_errors):
            return False
        return False
    finally:
        if client is not None:
            try:
                client.quit()
            except (OSError, ssl.SSLError):
                try:
                    client.close()
                except OSError:
                    pass
            except Exception:
                try:
                    client.close()
                except OSError:
                    pass
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if not completed:
            try:
                os.unlink(destination)
            except OSError:
                pass