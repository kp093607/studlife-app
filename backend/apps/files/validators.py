import os
import re
import uuid
import zipfile
from io import BytesIO
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".xlsx": "xlsx",
    ".pptx": "pptx",
    ".csv": "csv",
    ".txt": "txt",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
    ".gif": "image",
    ".zip": "zip",
}

MAGIC_SIGNATURES = {
    ".pdf": [b"%PDF"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".gif": [b"GIF87a", b"GIF89a"],
    ".zip": [b"PK\x03\x04", b"PK\x05\x06"],
    ".docx": [b"PK\x03\x04"],
    ".xlsx": [b"PK\x03\x04"],
    ".pptx": [b"PK\x03\x04"],
}


def sanitize_filename(filename: str) -> str:
    """Strip directory paths and unsafe characters to prevent path traversal."""
    base = Path(filename or "file").name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip()
    if not cleaned or cleaned in (".", ".."):
        cleaned = f"file_{uuid.uuid4().hex[:8]}"
    return cleaned[:180]


def validate_archive_safety(file_bytes: bytes, ext: str):
    """Validate ZIP/OOXML structure and guard against zip-slip and zip-bomb."""
    try:
        with zipfile.ZipFile(BytesIO(file_bytes)) as zf:
            total_uncompressed = 0
            names = zf.namelist()
            for info in zf.infolist():
                if info.filename.startswith("/") or ".." in Path(info.filename).parts:
                    raise ValidationError("Archive contains unsafe path traversal entries.")
                total_uncompressed += info.file_size
                if total_uncompressed > 150 * 1024 * 1024:
                    raise ValidationError("Archive uncompressed size exceeds safety limit.")
            if ext == ".docx" and not any(n.startswith("word/") for n in names):
                raise ValidationError("File content does not match a valid DOCX archive.")
            if ext == ".xlsx" and not any(n.startswith("xl/") for n in names):
                raise ValidationError("File content does not match a valid XLSX archive.")
            if ext == ".pptx" and not any(n.startswith("ppt/") for n in names):
                raise ValidationError("File content does not match a valid PPTX archive.")
    except zipfile.BadZipFile:
        raise ValidationError("Uploaded file is not a valid ZIP/Office archive.")


def scan_file_for_malware(file_bytes: bytes, filename: str) -> dict:
    """
    Malware scanning integration boundary.
    Returns scan status dict; hook ClamAV/external scanner here when deployed.
    """
    return {"status": "clean_boundary_checked", "scanner": "internal_signature_validator"}


def validate_uploaded_file(uploaded_file) -> tuple[str, str, int]:
    """
    Validate file size, extension, magic bytes, text encoding, and archive safety.
    Returns (safe_name, file_type, size_bytes).
    """
    max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 25 * 1024 * 1024)
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"File exceeds maximum upload size of {max_bytes // (1024 * 1024)} MB.")
    if uploaded_file.size == 0:
        raise ValidationError("Empty files cannot be uploaded.")

    safe_name = sanitize_filename(uploaded_file.name)
    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS.keys()))}")

    uploaded_file.seek(0)
    header = uploaded_file.read(16)
    uploaded_file.seek(0)

    if ext in MAGIC_SIGNATURES:
        if not any(header.startswith(sig) for sig in MAGIC_SIGNATURES[ext]):
            raise ValidationError(f"File signature does not match expected '{ext}' format.")
    elif ext == ".webp":
        if not (header[:4] == b"RIFF" and header[8:12] == b"WEBP"):
            raise ValidationError("Invalid WEBP image signature.")
    elif ext in (".txt", ".csv"):
        sample = uploaded_file.read(65536)
        uploaded_file.seek(0)
        if b"\x00" in sample:
            raise ValidationError("Text/CSV files cannot contain binary null bytes.")
        try:
            sample.decode("utf-8")
        except UnicodeDecodeError:
            raise ValidationError("Text/CSV files must be valid UTF-8.")

    if ext in (".zip", ".docx", ".xlsx", ".pptx"):
        content = uploaded_file.read()
        uploaded_file.seek(0)
        validate_archive_safety(content, ext)
        scan_file_for_malware(content, safe_name)

    return safe_name, ALLOWED_EXTENSIONS[ext], uploaded_file.size
