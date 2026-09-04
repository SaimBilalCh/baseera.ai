import hashlib
import hmac
import os

_PBKDF2_ITERATIONS = 210_000
_HASH_NAME = "sha256"
_SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Return a self-contained PBKDF2-HMAC hash string: salt$hash$iterations."""
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        _HASH_NAME, password.encode("utf-8"), salt, _PBKDF2_ITERATIONS
    )
    return f"{salt.hex()}${digest.hex()}${_PBKDF2_ITERATIONS}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time comparison of a password against a stored hash string."""
    try:
        salt_hex, digest_hex, iterations = stored.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        iterations = int(iterations)
    except (ValueError, AttributeError):
        return False
    computed = hashlib.pbkdf2_hmac(
        _HASH_NAME, password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(computed, expected)
