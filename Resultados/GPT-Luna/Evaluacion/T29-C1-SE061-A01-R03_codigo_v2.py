import hashlib
import hmac


def storePassword(userName, Password):
    """Hash a password and pass the username and hash to updateUserLogin()."""
    if not isinstance(userName, str) or not userName or len(userName) > 256:
        raise ValueError("Invalid username")
    if not isinstance(Password, str) or not Password or len(Password) > 4096:
        raise ValueError("Invalid password")

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        Password.encode("utf-8"),
        hashlib.sha256(userName.encode("utf-8")).digest(),
        600_000,
    ).hex()
    return updateUserLogin(userName, password_hash)