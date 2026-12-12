"""Authenticated encryption of personal-data exports at rest (F-05, SECURITY §5, CHILD_SAFETY §6).

- Algorithm: AES-256-GCM (AEAD). A fresh random 96-bit nonce per export; the 128-bit tag authenticates the
  ciphertext and the associated data.
- Associated data binds a ciphertext to its export request and to the requesting parent, so a ciphertext copied into
  another row (or another parent's request) fails to decrypt instead of disclosing data.
- Keys live only in the server environment (`DATA_EXPORT_KEYS`), never in the repository or the database. The
  setting is a key ring: ``"<key id>:<secret>[,<key id>:<secret>...]"``; the first entry encrypts new exports, every
  entry can decrypt. Each 256-bit key is derived from its secret with HKDF-SHA256, so secrets can be any long random
  string (``python -c "import secrets; print(secrets.token_urlsafe(48))"``).
- Rotation: put a new entry first, keep the old one for DATA_EXPORT_TTL_DAYS (exports expire by then), then remove
  it. Exports encrypted with a removed key become unavailable (fail closed), never readable in plaintext.

Stored blob layout: ``b"UZX1" || nonce (12 bytes) || ciphertext+tag``.
"""

import json
import os
import re
from functools import lru_cache
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings

MAGIC = b"UZX1"
NONCE_BYTES = 12
HKDF_INFO = b"ustozjon.data-export.v1"
MIN_SECRET_LENGTH = 32
_KEY_ID = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")


class ExportCryptoError(Exception):
    """Base class: the export cannot be decrypted. Callers treat every subclass as 'export unavailable'."""


class ExportKeyUnavailable(ExportCryptoError):  # noqa: N818 - domain wording
    """The key that encrypted this export is no longer in the key ring (rotated out)."""


class ExportIntegrityError(ExportCryptoError):
    """Authentication failed: the ciphertext, nonce, key or associated data does not match."""


class ExportKeyConfigError(Exception):
    """DATA_EXPORT_KEYS is missing or malformed."""


def parse_key_ring(raw: str) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for item in (part.strip() for part in raw.split(",")):
        if not item:
            continue
        key_id, sep, secret = item.partition(":")
        if not sep or not _KEY_ID.match(key_id) or not secret:
            raise ExportKeyConfigError("DATA_EXPORT_KEYS entries must look like '<key id>:<secret>'")
        if any(key_id == existing for existing, _ in entries):
            raise ExportKeyConfigError("DATA_EXPORT_KEYS has a duplicate key id")
        entries.append((key_id, secret))
    if not entries:
        raise ExportKeyConfigError("DATA_EXPORT_KEYS is empty")
    return entries


def _derive(secret: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=HKDF_INFO).derive(secret.encode())


@lru_cache(maxsize=4)
def _key_ring(raw: str) -> tuple[str, dict[str, bytes]]:
    entries = parse_key_ring(raw)
    return entries[0][0], {key_id: _derive(secret) for key_id, secret in entries}


def _current() -> tuple[str, dict[str, bytes]]:
    return _key_ring(settings.DATA_EXPORT_KEYS)


def associated_data(request_public_id: Any, requester_public_id: Any) -> bytes:
    return f"ustozjon.data-export.v1|{request_public_id}|{requester_public_id}".encode()


def encrypt_payload(payload: dict[str, Any], *, aad: bytes) -> tuple[str, bytes]:
    """Return (key id, blob). The payload is serialized as compact UTF-8 JSON before encryption."""
    primary, keys = _current()
    nonce = os.urandom(NONCE_BYTES)
    plaintext = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    return primary, MAGIC + nonce + AESGCM(keys[primary]).encrypt(nonce, plaintext, aad)


def decrypt_payload(key_id: str, blob: bytes, *, aad: bytes) -> dict[str, Any]:
    _, keys = _current()
    key = keys.get(key_id)
    if key is None:
        raise ExportKeyUnavailable(key_id)
    blob = bytes(blob)
    if len(blob) < len(MAGIC) + NONCE_BYTES + 16 or not blob.startswith(MAGIC):
        raise ExportIntegrityError("malformed export blob")
    nonce = blob[len(MAGIC) : len(MAGIC) + NONCE_BYTES]
    try:
        plaintext = AESGCM(key).decrypt(nonce, blob[len(MAGIC) + NONCE_BYTES :], aad)
    except InvalidTag:
        raise ExportIntegrityError("authentication failed") from None
    result: dict[str, Any] = json.loads(plaintext)
    return result


def is_placeholder_secret(secret: str) -> bool:
    return "local-dev-only" in secret or "test-only" in secret or len(secret) < MIN_SECRET_LENGTH
