import os
import uuid
from pathlib import Path

ALLOWED_EXTENSIONS = {
    "image": {"jpg", "jpeg", "png", "webp"},
    "video": {"mp4"},
    "audio": {"mp3", "wav"},
    "document": {"pdf", "docx", "doc", "txt", "csv", "md"},
}
MAX_FILE_SIZE = 50 * 1024 * 1024


def is_allowed_file(filename: str, media_type: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS.get(media_type, set())


def _has_valid_signature(data: bytes, ext: str) -> bool:
    signatures = {
        "jpg": data.startswith(b"\xff\xd8\xff"),
        "jpeg": data.startswith(b"\xff\xd8\xff"),
        "png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        "webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
        "pdf": data.startswith(b"%PDF-"),
        "docx": data.startswith(b"PK\x03\x04"),
        "doc": data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")),
        "mp3": data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0),
        "wav": data.startswith(b"RIFF") and data[8:12] == b"WAVE",
        "mp4": len(data) >= 12 and data[4:8] == b"ftyp",
    }
    # Plain-text formats and legacy .doc do not have one reliable magic signature.
    if ext in {"txt", "csv", "md"}:
        return b"\x00" not in data[:4096]
    return signatures.get(ext, False)


def validate_and_save_upload(file, media_type: str, upload_dir: str):
    if not file or not file.filename:
        return False, "No file provided"
    if not is_allowed_file(file.filename, media_type):
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS.get(media_type, set())))
        return False, f"Invalid format for {media_type}. Supported: {allowed}"

    ext = file.filename.rsplit(".", 1)[1].lower()
    os.makedirs(upload_dir, exist_ok=True)
    data = file.stream.read(MAX_FILE_SIZE + 1)
    if not data:
        return False, "The uploaded file is empty."
    if len(data) > MAX_FILE_SIZE:
        return False, "File exceeds the 50 MB size limit."
    if not _has_valid_signature(data, ext):
        return False, "File content does not match its filename or supported format."

    # Never use a user-supplied filename as the storage path.
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = Path(upload_dir) / filename
    with open(save_path, "xb") as destination:
        destination.write(data)
    return True, str(save_path.resolve())
