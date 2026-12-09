"""Field-level symmetric encryption utilities using Fernet (AES-128-CBC + HMAC-SHA256)."""
from __future__ import annotations

import base64
import hashlib
import logging

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_fernet() -> Fernet:
    configured = getattr(settings, "FIELD_ENCRYPTION_KEY", "") or ""
    if configured:
        key_bytes = configured.encode("utf-8")
    else:
        # Derive a valid 32-byte URL-safe base64 Fernet key from SECRET_KEY for dev/test
        digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
        key_bytes = base64.urlsafe_b64encode(digest)
    return Fernet(key_bytes)


def encrypt_value(plaintext: str | None) -> str:
    """Encrypt a sensitive string into a prefixed Fernet token."""
    if not plaintext:
        return ""
    if plaintext.startswith("enc::"):
        return plaintext
    token = _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")
    return f"enc::{token}"


def decrypt_value(ciphertext: str | None) -> str:
    """Decrypt a prefixed Fernet token back to plaintext."""
    if not ciphertext:
        return ""
    if not ciphertext.startswith("enc::"):
        return ciphertext
    token = ciphertext[5:].encode("utf-8")
    try:
        return _get_fernet().decrypt(token).decode("utf-8")
    except InvalidToken:
        logger.warning("Failed to decrypt field token; returning masked placeholder.")
        return "[UNAVAILABLE]"


def mask_sensitive(value: str | None, keep_last: int = 4) -> str:
    """Mask sensitive identifiers for safe UI/API display."""
    if not value:
        return ""
    plain = decrypt_value(value)
    if len(plain) <= keep_last:
        return "*" * len(plain)
    return ("*" * (len(plain) - keep_last)) + plain[-keep_last:]
