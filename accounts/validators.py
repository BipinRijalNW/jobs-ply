from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx"}


def validate_resume_file(file):
    """Validate resume extension, size, and basic magic bytes."""
    extension = Path(file.name).suffix.lower().lstrip(".")
    if extension not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError("Upload a PDF or DOCX file.")

    max_bytes = settings.MAX_RESUME_MB * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError(f"Resume must be {settings.MAX_RESUME_MB} MB or smaller.")

    file.seek(0)
    header = file.read(8)
    file.seek(0)

    if extension == "pdf" and not header.startswith(b"%PDF-"):
        raise ValidationError("This file does not look like a valid PDF.")
    if extension == "docx" and not header.startswith(b"PK\x03\x04"):
        raise ValidationError("This file does not look like a valid DOCX.")


def resume_upload_to(instance, filename):
    """Generate a safe, unique private path for a resume."""
    owner_id = getattr(instance, "user_id", None) or getattr(instance, "applicant_id", "unknown")
    suffix = Path(filename).suffix.lower()
    return f"resumes/{owner_id}/{uuid4().hex}{suffix}"
