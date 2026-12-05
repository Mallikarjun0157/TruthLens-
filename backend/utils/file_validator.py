from werkzeug.utils import secure_filename
import os

ALLOWED_EXTENSIONS = {
    'image': {'jpg', 'jpeg', 'png', 'webp'},
    'video': {'mp4'},
    'audio': {'mp3', 'wav'},
    'document': {'pdf', 'docx', 'doc', 'txt', 'csv', 'md'}
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

def is_allowed_file(filename: str, media_type: str) -> bool:
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS.get(media_type, set())

def validate_and_save_upload(file, media_type: str, upload_dir: str):
    if not file or not file.filename:
        return False, "No file provided"
        
    if not is_allowed_file(file.filename, media_type):
        allowed = ", ".join(ALLOWED_EXTENSIONS.get(media_type, []))
        return False, f"Invalid format for {media_type}. Supported: {allowed}"
        
    filename = secure_filename(file.filename)
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, filename)
    file.save(save_path)
    
    return True, save_path
