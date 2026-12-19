"""Password hashing and policy (D034). bcrypt, after reducing the password with SHA-256: bcrypt itself ignores
everything past 72 bytes, so long passphrases would otherwise be silently truncated."""
from __future__ import annotations

import base64
import hashlib

import bcrypt

MIN_LENGTH, MAX_LENGTH = 10, 128


def _prehash(password: str) -> bytes:
    return base64.b64encode(hashlib.sha256(password.encode("utf-8")).digest())


def hash_password(password: str, rounds: int = 12) -> str:
    return bcrypt.hashpw(_prehash(password), bcrypt.gensalt(rounds)).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_prehash(password), hashed.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return False


def check_policy(password: str, username: str = "") -> None:
    """Raise ValueError with a plain message if the password is not acceptable."""
    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        raise ValueError(f"Use a password of {MIN_LENGTH} to {MAX_LENGTH} characters.")
    if len(set(password)) < 4:
        raise ValueError("Use a password with more variety.")
    if username and username.lower() in password.lower():
        raise ValueError("The password must not contain the user name.")
