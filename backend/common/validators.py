"""Input and file upload security validators."""
from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_uploaded_file(uploaded_file) -> None:
    """Validate uploaded file extension, filename traversal, and maximum byte size."""
    if uploaded_file is None:
        return
    name = Path(uploaded_file.name).name
    if ".." in uploaded_file.name or "/" in uploaded_file.name or "\\" in uploaded_file.name:
        if Path(uploaded_file.name).name != uploaded_file.name.replace("\\", "/").split("/")[-1]:
            raise ValidationError("Invalid file path.")
    ext = Path(name).suffix.lower()
    allowed = getattr(
        settings,
        "ALLOWED_UPLOAD_EXTENSIONS",
        {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".csv", ".json"},
    )
    if ext not in allowed:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed))}")
    max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"File size exceeds maximum allowed {max_bytes // (1024 * 1024)} MB.")
