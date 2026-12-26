import os
import struct
import tempfile
import unittest
from PIL import Image

from services.video_detection_service import VideoDetectionService
from services.investigation_coordinator import run_audit_investigation


def _make_box(box_type: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + box_type + payload


def _make_minimal_mp4(extra_udta: bytes = b"") -> bytes:
    ftyp = _make_box(b"ftyp", b"isom\x00\x00\x02\x00isomiso2mp41")
    # mvhd version 0: creation_time = 2082844800 + 1700000000 (2023)
    ctime = 2082844800 + 1700000000
    mvhd_payload = struct.pack(">IIIIII", 0, ctime, ctime, 1000, 5000, 0x00010000) + b"\x00" * 80
    mvhd = _make_box(b"mvhd", mvhd_payload)
    udta = _make_box(b"udta", extra_udta) if extra_udta else b""
    moov = _make_box(b"moov", mvhd + udta)
    return ftyp + moov


class VideoDetectionTests(unittest.TestCase):
    def test_ai_video_signature_returns_unverified(self):
        data = _make_minimal_mp4(_make_box(b"\xa9too", b"OpenAI Sora trainedAlgorithmicMedia"))
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(data)
            path = tf.name
        try:
            res = VideoDetectionService.analyze_video(path)
            self.assertEqual(res["verdict"], "UNVERIFIED")
            self.assertEqual(res["classification"], "Potentially AI-generated")
            self.assertIn("OpenAI Sora", res["suspected_ai_models"])
        finally:
            os.unlink(path)

    def test_camera_provenance_video_returns_verified(self):
        data = _make_minimal_mp4(_make_box(b"\xa9mak", b"Apple iPhone 15 Pro"))
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(data)
            path = tf.name
        try:
            res = VideoDetectionService.analyze_video(path)
            self.assertEqual(res["verdict"], "VERIFIED")
            self.assertEqual(res["classification"], "No strong manipulation indicators detected")
        finally:
            os.unlink(path)

    def test_stripped_unreadable_video_returns_unverified(self):
        data = _make_minimal_mp4()
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(data)
            path = tf.name
        try:
            res = VideoDetectionService.analyze_video(path)
            self.assertEqual(res["verdict"], "UNVERIFIED")
        finally:
            os.unlink(path)

    def test_temporal_discontinuity_detected_across_frames(self):
        dark = Image.new("RGB", (128, 128), (10, 10, 10))
        bright = Image.new("RGB", (128, 128), (245, 245, 245))
        res = VideoDetectionService._analyze_frames_and_temporal([(dark, b""), (bright, b"")])
        self.assertTrue(len(res["temporal_anomalies"]) > 0)

    def test_coordinator_routes_video_input_type(self):
        data = _make_minimal_mp4(_make_box(b"\xa9too", b"Runway Gen-3"))
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(data)
            path = tf.name
        try:
            res = run_audit_investigation({"input_type": "video", "uploaded_media": path})
            self.assertTrue(res["title"].startswith("Video Audit:"))
            self.assertEqual(res["fact_verification"]["verdict"], "UNVERIFIED")
            self.assertEqual(res["media_analysis"]["media_type"], "video")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
