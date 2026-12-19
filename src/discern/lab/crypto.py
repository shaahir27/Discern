"""Authenticated encryption for stored data (D034): AES-256-GCM with a fresh random nonce per value.

The `context` string (table and row) is authenticated but not stored, so a ciphertext copied into another row or
table fails to open. Sample IDs are looked up through a keyed hash (blind index), so the database holds none."""
from __future__ import annotations

import hashlib
import hmac
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

_VERSION = b"\x01"
_NONCE = 12


class VaultError(ValueError):
    """A stored value could not be opened: wrong key, damaged data or the wrong context."""


class Vault:
    def __init__(self, data_key: bytes) -> None:
        if len(data_key) != 32:
            raise ValueError("The data key must be 32 bytes.")
        self._aead = AESGCM(data_key)
        self._index_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"discern-blind-index-v1").derive(data_key)
        self._chain_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"discern-audit-chain-v1").derive(data_key)

    def seal(self, plaintext: bytes, context: str) -> bytes:
        nonce = os.urandom(_NONCE)
        return _VERSION + nonce + self._aead.encrypt(nonce, plaintext, context.encode("utf-8"))

    def open(self, blob: bytes, context: str) -> bytes:
        blob = bytes(blob)
        if len(blob) < 1 + _NONCE + 16 or blob[:1] != _VERSION:
            raise VaultError("Stored value is damaged.")
        try:
            return self._aead.decrypt(blob[1:1 + _NONCE], blob[1 + _NONCE:], context.encode("utf-8"))
        except InvalidTag:
            raise VaultError("Stored value cannot be opened with this key and context.") from None

    def seal_json(self, value: object, context: str) -> bytes:
        return self.seal(json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8"), context)

    def open_json(self, blob: bytes, context: str) -> object:
        return json.loads(self.open(blob, context).decode("utf-8"))

    def blind_index(self, value: str) -> str:
        """Keyed hash used to look a sample up without storing its ID."""
        return hmac.new(self._index_key, value.encode("utf-8"), hashlib.sha256).hexdigest()

    def chain_mac(self, text: str) -> str:
        """Keyed hash for the audit chain: whoever can edit the database file but does not hold the data key cannot
        recompute a valid chain after changing, removing or adding a row."""
        return hmac.new(self._chain_key, text.encode("utf-8"), hashlib.sha256).hexdigest()
