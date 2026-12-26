import io
import os
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

from config import Config
from services.image_detection_service import ImageDetectionService
from services.report_generator import ReportGeneratorService


class ImageAndReportTests(unittest.TestCase):
    def test_ai_metadata_image_returns_unverified_with_source(self):
        img = Image.new("RGB", (64, 64), (100, 120, 140))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        payload = buf.getvalue() + b"trainedAlgorithmicMedia chatgpt"

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
            tf.write(payload)
            path = tf.name
        try:
            res = ImageDetectionService.analyze_image(path)
            self.assertEqual(res["verdict"], "UNVERIFIED")
            self.assertEqual(res["classification"], "Potentially AI-generated")
            self.assertIn("source_origin", res)
            self.assertIn("OpenAI ChatGPT", res["source_origin"]["source_place"])
        finally:
            os.unlink(path)

    def test_stripped_image_without_gemini_returns_unverified(self):
        img = Image.new("RGB", (64, 64), (20, 40, 60))
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
            img.save(tf, format="JPEG")
            path = tf.name
        try:
            with patch.object(Config, "GEMINI_API_KEY", ""):
                res = ImageDetectionService.analyze_image(path)
            self.assertEqual(res["verdict"], "UNVERIFIED")
            self.assertIn("source_origin", res)
        finally:
            os.unlink(path)

    def test_camera_exif_image_returns_verified(self):
        img = Image.new("RGB", (64, 64), (80, 90, 100))
        exif = img.getexif()
        exif[271] = "Apple"        # Make
        exif[272] = "iPhone 15"    # Model
        exif[306] = "2026:01:01 12:00:00"  # DateTime
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
            img.save(tf, format="JPEG", exif=exif)
            path = tf.name
        try:
            res = ImageDetectionService.analyze_image(path)
            self.assertEqual(res["verdict"], "VERIFIED")
            self.assertTrue(res["source_origin"]["source_place"].startswith("Hardware Camera"))
        finally:
            os.unlink(path)

    def test_report_generator_compiles_expected_fields(self):
        doc = {
            "_id": "abc123",
            "title": "Sample Audit",
            "input_type": "text",
            "fact_verification": {"verdict": "VERIFIED", "confidence": 0.9, "limitations": []},
            "extracted_claims": [{"claim": "Water boils at 100C."}],
            "source_evidence": [{"source_name": "Wikipedia"}],
            "media_analysis": None,
            "provenance": None,
        }
        report = ReportGeneratorService.compile_report(doc)
        self.assertEqual(report["audit_id"], "abc123")
        self.assertEqual(report["summary"]["verdict"], "VERIFIED")
        self.assertEqual(len(report["claims"]), 1)
        self.assertEqual(len(report["evidence"]), 1)

    def test_production_config_requires_non_localhost_mongodb_uri(self):
        with patch.object(Config, "ENV", "production"), \
             patch.object(Config, "SECRET_KEY", "a-strong-production-secret-key-32-chars"), \
             patch.object(Config, "JWT_SECRET_KEY", "another-strong-jwt-secret-key-32-chars"), \
             patch.object(Config, "DEBUG", False), \
             patch.object(Config, "MONGODB_URI", "mongodb://localhost:27017/truthlens"):
            with self.assertRaises(RuntimeError):
                Config.validate()


if __name__ == "__main__":
    unittest.main()
