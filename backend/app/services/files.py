from pathlib import PurePosixPath

from fastapi import HTTPException

MAX_FILE = 10 * 1_048_576
OFFICE = "application/vnd.openxmlformats-officedocument."
TYPES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".docx": (OFFICE + "wordprocessingml.document", b"PK\x03\x04"),
    ".xlsx": (OFFICE + "spreadsheetml.sheet", b"PK\x03\x04"),
    ".txt": ("text/plain", b""),
    ".csv": ("text/csv", b""),
}


def inspect(name: str, data: bytes) -> tuple[str, str]:
    clean = "".join(c for c in PurePosixPath(name.replace("\\", "/")).name if c.isprintable())[-200:]
    kind = TYPES.get(PurePosixPath(clean).suffix.lower())
    if not data or len(data) > MAX_FILE:
        raise HTTPException(413, "Files must be between 1 byte and 10 MB")
    if not kind or not data.startswith(kind[1]) or (not kind[1] and b"\x00" in data):
        raise HTTPException(415, "Unsupported or mismatched file type")
    return clean, kind[0]
