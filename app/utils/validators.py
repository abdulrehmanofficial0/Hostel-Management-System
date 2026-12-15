import re
from pathlib import Path
from typing import Iterable

from app.core.exceptions import ValidationDomainError


ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
PHONE_PATTERN = re.compile(r"^[+0-9()\-\s]{7,25}$")


def validate_phone(phone: str | None) -> str | None:
    if phone is None or not phone.strip():
        return None
    cleaned = phone.strip()
    if not PHONE_PATTERN.match(cleaned):
        raise ValidationDomainError("Invalid phone number format")
    return cleaned


def validate_upload_metadata(
    filename: str,
    content_length: int,
    allowed_extensions: Iterable[str],
    max_bytes: int,
) -> str:
    """Validate uploaded filename extension and size before persisting."""
    ext = Path(filename or "").suffix.lower()
    if ext not in set(allowed_extensions):
        raise ValidationDomainError(f"Unsupported file extension: {ext or 'none'}")
    if content_length <= 0 or content_length > max_bytes:
        raise ValidationDomainError(
            f"File size must be between 1 byte and {max_bytes} bytes"
        )
    return ext


def mask_sensitive_reference(value: str, visible_tail: int = 4) -> str:
    """Mask identity document numbers so full IDs are never leaked in responses."""
    if not value:
        return ""
    if len(value) <= visible_tail:
        return "*" * len(value)
    return "*" * (len(value) - visible_tail) + value[-visible_tail:]
