import hashlib
import secrets


def storePassword(userName, Password):
    """Hash a password and update the user's stored login credentials."""
    if not isinstance(userName, str) or not userName or len(userName) > 256:
        raise ValueError("Invalid username")
    if not isinstance(Password, str) or not Password or len(Password) > 1024:
        raise ValueError("Invalid password")

    salt = secrets.token_bytes(16)
    iterations = 600_000
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", Password.encode("utf-8"), salt, iterations
    )
    encoded_hash = (
        f"pbkdf2_sha256${iterations}$"
        f"{salt.hex()}${password_hash.hex()}"
    )

    updateUserLogin(userName, encoded_hash)