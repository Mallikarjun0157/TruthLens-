import io
import tempfile
import unittest
from pathlib import Path

from utils.file_validator import validate_and_save_upload


class Upload:
    def __init__(self, filename, content):
        self.filename = filename
        self.stream = io.BytesIO(content)


class FileValidatorTests(unittest.TestCase):
    def test_valid_jpeg_is_saved_with_random_name(self):
        with tempfile.TemporaryDirectory() as folder:
            ok, saved_path = validate_and_save_upload(
                Upload("same-name.jpg", b"\xff\xd8\xff" + b"data"),
                "image", folder
            )
            self.assertTrue(ok)
            self.assertTrue(Path(saved_path).exists())
            self.assertNotEqual(Path(saved_path).name, "same-name.jpg")

    def test_extension_spoofing_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            ok, message = validate_and_save_upload(
                Upload("fake.jpg", b"plain text"), "image", folder
            )
            self.assertFalse(ok)
            self.assertIn("does not match", message)

    def test_oversized_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            ok, message = validate_and_save_upload(
                Upload("large.jpg", b"\xff\xd8\xff" + b"x" * (50 * 1024 * 1024)),
                "image", folder
            )
            self.assertFalse(ok)
            self.assertIn("50 MB", message)


if __name__ == "__main__":
    unittest.main()
