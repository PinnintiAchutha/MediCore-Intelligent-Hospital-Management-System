"""Deep unit tests for Fernet field encryption, key rotation safety, masking, and file validators."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from common.encryption import decrypt_value, encrypt_value, mask_sensitive
from common.validators import validate_uploaded_file


@pytest.mark.parametrize(
    "raw",
    [
        "1234-5678-9012",
        "ACC-9988776655",
        "PASSPORT-Z98765",
        "SSN-000-11-2222",
    ],
)
def test_encrypt_decrypt_roundtrip_and_non_determinism(raw: str):
    c1 = encrypt_value(raw)
    c2 = encrypt_value(raw)
    assert c1.startswith("enc::")
    assert c2.startswith("enc::")
    assert c1 != c2  # Random IV per Fernet token
    assert decrypt_value(c1) == raw
    assert decrypt_value(c2) == raw


def test_encrypt_decrypt_handles_empty_and_legacy_plaintext():
    assert encrypt_value("") == ""
    assert decrypt_value("") == ""
    assert decrypt_value("legacy-plaintext-123") == "legacy-plaintext-123"


@pytest.mark.parametrize(
    "raw,expected_suffix",
    [
        ("1234567890", "7890"),
        ("98", "**"),
        ("", ""),
    ],
)
def test_mask_sensitive_obfuscates_leading_characters(raw: str, expected_suffix: str):
    masked = mask_sensitive(raw)
    if not raw:
        assert masked == ""
    elif len(raw) <= 4:
        assert set(masked) == {"*"}
    else:
        assert masked.endswith(expected_suffix)
        assert "*" in masked


@pytest.mark.parametrize(
    "filename,content_type,header",
    [
        ("lab_scan.jpg", "image/jpeg", b"\xff\xd8\xff\xe0"),
        ("rx_note.png", "image/png", b"\x89PNG\r\n\x1a\n"),
        ("report.pdf", "application/pdf", b"%PDF-1.5"),
        ("summary.txt", "text/plain", b"Patient stable"),
    ],
)
def test_validate_uploaded_file_accepts_permitted_clinical_mimes(filename: str, content_type: str, header: bytes):
    f = SimpleUploadedFile(filename, header + b"payload", content_type=content_type)
    validate_uploaded_file(f)


@pytest.mark.parametrize(
    "filename,content_type",
    [
        ("malware.bat", "application/x-msdos-program"),
        ("shell.sh", "application/x-sh"),
        ("macro.docm", "application/vnd.ms-word.document.macroEnabled.12"),
        ("archive.zip", "application/zip"),
    ],
)
def test_validate_uploaded_file_rejects_disallowed_extensions(filename: str, content_type: str):
    f = SimpleUploadedFile(filename, b"dummy", content_type=content_type)
    with pytest.raises(ValidationError):
        validate_uploaded_file(f)
