import io
import os
import re
import shutil
import struct
import subprocess
import tempfile
from datetime import datetime, timezone
from PIL import Image, ImageChops

from services.gemini_service import GeminiService
from services.provenance_service import ProvenanceService


# MP4 epoch starts 1904-01-01 00:00:00 UTC
_MP4_EPOCH_OFFSET = 2082844800

AI_VIDEO_MODEL_PATTERNS = [
    ("OpenAI Sora", [rb"\bsora\b", rb"\bopenai\b", rb"\bchatgpt\b"]),
    ("Google Veo", [rb"\bveo\b", rb"\bdeepmind\b", rb"\bsynthid\b"]),
    ("Runway Gen", [rb"\brunway\b", rb"\bgen-2\b", rb"\bgen-3\b", rb"\bgen-4\b", rb"runwayml"]),
    ("Kling AI", [rb"\bkling\b", rb"kuaishou"]),
    ("Pika", [rb"pika\.art", rb"pikalabs", rb"\bpika_"]),
    ("Luma Dream Machine", [rb"lumalabs", rb"dream\s*machine"]),
    ("Hailuo / MiniMax", [rb"\bhailuo\b", rb"\bminimax\b"]),
    ("Synthesia", [rb"\bsynthesia\b"]),
    ("HeyGen", [rb"\bheygen\b"]),
    ("D-ID", [rb"d-id\.com", rb"did-studio"]),
    ("Stable Video / ComfyUI / Wan", [rb"comfyui", rb"stable\s*video", rb"animatediff", rb"cogvideo", rb"wan2\.", rb"svd_xt"]),
]

HARDWARE_CAMERA_BRANDS = [
    "apple", "iphone", "ipad", "samsung", "sm-", "pixel", "google",
    "xiaomi", "oneplus", "oppo", "vivo", "huawei", "sony", "canon",
    "nikon", "fujifilm", "panasonic", "gopro", "dji", "insta360",
]

STANDARD_EDITORS = [
    "lavf", "ffmpeg", "handbrake", "premiere", "after effects",
    "davinci", "final cut", "capcut", "imovie", "libx264", "libx265",
]


def _parse_mp4_boxes(data: bytes, start: int, end: int, depth: int = 0):
    """Yields (box_type, payload_bytes) for ISO-BMFF/MP4 boxes recursively."""
    if depth > 5:
        return
    container_boxes = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"udta", b"meta", b"ilst"}
    pos = start
    while pos + 8 <= end:
        size = struct.unpack(">I", data[pos:pos + 4])[0]
        box_type = data[pos + 4:pos + 8]
        header_len = 8
        if size == 1 and pos + 16 <= end:
            size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
            header_len = 16
        elif size == 0:
            size = end - pos
        if size < header_len or pos + size > end:
            break

        payload_start = pos + header_len
        payload_end = pos + size
        yield box_type, data[payload_start:payload_end]

        if box_type in container_boxes:
            sub_start = payload_start + (4 if box_type == b"meta" else 0)
            if sub_start < payload_end:
                yield from _parse_mp4_boxes(data, sub_start, payload_end, depth + 1)

        pos += size


def _parse_mp4_metadata(file_path: str) -> dict:
    """Extracts container brand, creation time, duration, resolution, and encoder/source tags."""
    info = {
        "major_brand": None,
        "compatible_brands": [],
        "creation_time": None,
        "duration_sec": None,
        "resolution": None,
        "encoders": [],
        "camera_brand": None,
        "editor_tool": None,
        "location": None,
        "_metadata_blob": b"",
    }
    try:
        file_size = os.path.getsize(file_path)
        with open(file_path, "rb") as f:
            head = f.read(min(file_size, 2 * 1024 * 1024))

        # If moov is at the end of the file, also inspect tail
        tail = b""
        if file_size > len(head):
            with open(file_path, "rb") as f:
                f.seek(max(0, file_size - 2 * 1024 * 1024))
                tail = f.read()

        chunks = [head] + ([tail] if tail else [])
        raw_strings = []
        metadata_parts = []
        max_w, max_h = 0, 0

        for chunk in chunks:
            for box_type, payload in _parse_mp4_boxes(chunk, 0, len(chunk)):
                if box_type in (b"ftyp", b"udta", b"meta", b"ilst", b"uuid", b"\xa9too", b"\xa9enc", b"\xa9mak", b"\xa9mod", b"\xa9swr", b"data", b"name"):
                    metadata_parts.append(payload[:262144])

                if box_type == b"ftyp" and len(payload) >= 4:
                    info["major_brand"] = payload[:4].decode("ascii", errors="ignore").strip()
                    brands = []
                    for i in range(8, len(payload) - 3, 4):
                        b = payload[i:i + 4].decode("ascii", errors="ignore").strip()
                        if b and b.isprintable():
                            brands.append(b)
                    info["compatible_brands"] = brands[:8]

                elif box_type == b"mvhd" and len(payload) >= 24:
                    version = payload[0]
                    if version == 0 and len(payload) >= 20:
                        ctime, _mtime, timescale, duration = struct.unpack(">IIII", payload[4:20])
                    elif version == 1 and len(payload) >= 32:
                        ctime, _mtime, timescale, duration = struct.unpack(">QQIQ", payload[4:32])
                    else:
                        ctime, timescale, duration = 0, 0, 0

                    if ctime > _MP4_EPOCH_OFFSET:
                        dt = datetime.fromtimestamp(ctime - _MP4_EPOCH_OFFSET, tz=timezone.utc)
                        if 1995 <= dt.year <= 2100:
                            info["creation_time"] = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
                    if timescale > 0 and duration > 0:
                        info["duration_sec"] = round(duration / timescale, 2)

                elif box_type == b"tkhd" and len(payload) >= 84:
                    version = payload[0]
                    offset = 76 if version == 0 else 88
                    if len(payload) >= offset + 8:
                        w_fixed, h_fixed = struct.unpack(">II", payload[offset:offset + 8])
                        w, h = w_fixed >> 16, h_fixed >> 16
                        if 16 <= w <= 16384 and 16 <= h <= 16384 and w * h > max_w * max_h:
                            max_w, max_h = w, h

                elif box_type in (b"\xa9xyz", b"loci"):
                    loc_match = re.search(rb"[+-]\d+\.\d+[+-]\d+\.\d+(?:[+-]\d+\.\d+)?", payload)
                    if loc_match and not info["location"]:
                        info["location"] = loc_match.group(0).decode("ascii", errors="ignore")

                elif box_type in (b"\xa9too", b"\xa9enc", b"\xa9mak", b"\xa9mod", b"\xa9swr", b"data", b"name"):
                    decoded = re.findall(rb"[ -~]{4,120}", payload)
                    for item in decoded:
                        s = item.decode("ascii", errors="ignore").strip()
                        if s and s not in raw_strings:
                            raw_strings.append(s)

        if max_w and max_h:
            info["resolution"] = f"{max_w}x{max_h}"

        # Also scan metadata strings for encoder/camera hints
        joined_lower = " ".join(raw_strings).lower()
        info["encoders"] = raw_strings[:8]

        for brand in HARDWARE_CAMERA_BRANDS:
            if brand in joined_lower:
                info["camera_brand"] = brand.upper() if len(brand) <= 3 else brand.title()
                break

        for tool in STANDARD_EDITORS:
            if tool in joined_lower:
                info["editor_tool"] = tool
                break

        # Also check head bytes for x264 / Lavf / WhatsApp encoder strings if udta was absent
        if not info["editor_tool"]:
            head_lower = head[:32768].lower()
            for tool in STANDARD_EDITORS:
                if tool.encode("ascii") in head_lower:
                    info["editor_tool"] = tool
                    break
            if not info["editor_tool"] and b"x264" in head_lower:
                info["editor_tool"] = "x264"

        info["_metadata_blob"] = b"\n".join(metadata_parts).lower()
    except Exception:
        pass
    return info


class VideoDetectionService:

    @staticmethod
    def _extract_keyframes(file_path: str, max_frames: int = 6):
        """
        Extracts up to `max_frames` evenly spaced keyframes as (PIL.Image, jpeg_bytes).
        Uses OpenCV if installed, otherwise falls back to ffmpeg CLI if available.
        """
        frames = []
        method = None

        # 1. Try OpenCV
        try:
            import cv2  # type: ignore
            cap = cv2.VideoCapture(file_path)
            if cap.isOpened():
                total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
                indices = (
                    [int(i * total / max_frames) for i in range(max_frames)]
                    if total >= max_frames
                    else list(range(max(1, total)))
                )
                for idx in indices[:max_frames]:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        continue
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(rgb)
                    buf = io.BytesIO()
                    pil_img.save(buf, format="JPEG", quality=88)
                    frames.append((pil_img, buf.getvalue()))
                cap.release()
                if frames:
                    return frames, {"method": "opencv", "total_frames": total, "fps": round(fps, 2)}
        except Exception:
            pass

        # 2. Fallback to ffmpeg CLI if installed
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            try:
                with tempfile.TemporaryDirectory() as tmpdir:
                    out_pattern = os.path.join(tmpdir, "frame_%02d.jpg")
                    cmd = [
                        ffmpeg_bin, "-y", "-i", file_path,
                        "-vf", "fps=1,scale='min(720,iw)':-1",
                        "-frames:v", str(max_frames),
                        "-q:v", "4", out_pattern
                    ]
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False)
                    for fname in sorted(os.listdir(tmpdir)):
                        if fname.endswith(".jpg"):
                            fpath = os.path.join(tmpdir, fname)
                            with open(fpath, "rb") as jf:
                                jbytes = jf.read()
                            pil_img = Image.open(io.BytesIO(jbytes)).convert("RGB")
                            frames.append((pil_img, jbytes))
                    if frames:
                        method = "ffmpeg"
            except Exception:
                pass

        return frames, {"method": method, "total_frames": len(frames), "fps": None}

    @staticmethod
    def _analyze_frames_and_temporal(frames: list) -> dict:
        """
        Performs frame-level ELA/sharpness inspection and temporal consistency checks
        (luminance jumps, histogram drift, and face-region stability when OpenCV is available).
        """
        if not frames:
            return {
                "frames_analyzed": 0,
                "frame_anomalies": [],
                "temporal_anomalies": [],
                "face_count_detected": 0,
                "avg_ela_score": None,
            }

        ela_scores = []
        mean_lumas = []
        histograms = []
        frame_anomalies = []
        temporal_anomalies = []

        for idx, (pil_img, _) in enumerate(frames):
            rgb = pil_img.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, "JPEG", quality=90)
            buf.seek(0)
            resaved = Image.open(buf)
            diff = ImageChops.difference(rgb, resaved)
            extrema = diff.getextrema()
            max_diff = max(ex[1] for ex in extrema) if extrema else 0
            ela = round(max_diff / 255.0, 3)
            ela_scores.append(ela)
            if max_diff > 135:
                frame_anomalies.append(f"Frame {idx + 1}: high localized ELA compression variance ({ela})")

            gray = rgb.convert("L").resize((128, 128))
            pixels = list(gray.getdata())
            mean_luma = sum(pixels) / len(pixels)
            mean_lumas.append(mean_luma)
            histograms.append(gray.histogram())

        # Temporal consistency across consecutive frames
        for i in range(1, len(mean_lumas)):
            luma_jump = abs(mean_lumas[i] - mean_lumas[i - 1])
            h1, h2 = histograms[i - 1], histograms[i]
            total_px = sum(h1) or 1
            hist_diff = sum(abs(a - b) for a, b in zip(h1, h2)) / (2.0 * total_px)

            if luma_jump > 65 and hist_diff > 0.55:
                temporal_anomalies.append(
                    f"Abrupt temporal discontinuity between frames {i} and {i + 1} (luminance shift {luma_jump:.1f}, histogram drift {hist_diff:.2f})"
                )

        # Optional OpenCV face-region temporal check
        face_count = 0
        try:
            import cv2  # type: ignore
            import numpy as np  # type: ignore

            cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
            if os.path.exists(cascade_path):
                face_cascade = cv2.CascadeClassifier(cascade_path)
                face_sharpness_ratios = []
                for pil_img, _ in frames:
                    arr = np.array(pil_img.convert("L"))
                    faces = face_cascade.detectMultiScale(arr, scaleFactor=1.15, minNeighbors=5, minSize=(40, 40))
                    if len(faces) > 0:
                        face_count += 1
                        x, y, w, h = faces[0]
                        face_roi = arr[y:y + h, x:x + w]
                        bg_roi = arr
                        face_lap = float(cv2.Laplacian(face_roi, cv2.CV_64F).var())
                        bg_lap = float(cv2.Laplacian(bg_roi, cv2.CV_64F).var()) + 1e-5
                        face_sharpness_ratios.append(face_lap / bg_lap)

                if len(face_sharpness_ratios) >= 2:
                    ratio_spread = max(face_sharpness_ratios) / (min(face_sharpness_ratios) + 1e-5)
                    if ratio_spread > 6.5:
                        temporal_anomalies.append(
                            f"Temporal facial sharpness instability across frames (variance ratio {ratio_spread:.1f}x), possible face-swap artifact"
                        )
        except Exception:
            pass

        return {
            "frames_analyzed": len(frames),
            "frame_anomalies": frame_anomalies,
            "temporal_anomalies": temporal_anomalies,
            "face_count_detected": face_count,
            "avg_ela_score": round(sum(ela_scores) / len(ela_scores), 3) if ela_scores else None,
        }

    @staticmethod
    def analyze_video(file_path: str) -> dict:
        """
        Performs multi-layer video forensics:
        1. Frame-level AI image detection (ELA + Gemini Vision on keyframes when available)
        2. Temporal deepfake detection (cross-frame luminance/histogram/face consistency)
        3. AI-generated video model analysis (container & binary signatures + multimodal check)
        4. Original source & provenance checks (MP4 ISO-BMFF metadata + C2PA/IPTC)
        """
        if not file_path or not os.path.exists(file_path):
            return {
                "status": "failed",
                "media_type": "video",
                "classification": "Not analyzed",
                "verdict": "UNVERIFIED",
                "confidence": None,
                "indicators": [],
                "limitations": ["Video file inaccessible or not found."],
                "model": {"name": "TruthLens Video Forensics Engine", "version": "2.0"}
            }

        filename = os.path.basename(file_path)
        file_size_kb = round(os.path.getsize(file_path) / 1024, 2)

        # ── 1. Original Source & Container Provenance Inspection ──
        mp4_meta = _parse_mp4_metadata(file_path)
        metadata_blob = mp4_meta.pop("_metadata_blob", b"")
        prov_res = ProvenanceService.inspect_provenance(file_path)

        # ── 2. AI-Generated Video Model Signature Scan (Metadata Boxes Only) ──
        ai_signatures = []
        suspected_models = []
        if metadata_blob:
            if b"trainedalgorithmicmedia" in metadata_blob:
                ai_signatures.append("C2PA / IPTC DigitalSourceType: trainedAlgorithmicMedia (AI-generated video)")
            if b"containsaigeneratedcontent" in metadata_blob:
                ai_signatures.append("Metadata Tag: ContainsAiGeneratedContent='Yes'")

            for model_name, patterns in AI_VIDEO_MODEL_PATTERNS:
                for pat in patterns:
                    if re.search(pat, metadata_blob):
                        suspected_models.append(model_name)
                        ai_signatures.append(f"AI Video Model Marker: {model_name} signature detected in container/metadata")
                        break

        suspected_models = list(dict.fromkeys(suspected_models))

        # ── 3. Frame Extraction & Frame/Temporal Analysis ──
        frames, extract_info = VideoDetectionService._extract_keyframes(file_path, max_frames=6)
        frame_temporal = VideoDetectionService._analyze_frames_and_temporal(frames)

        # Optional Gemini Vision multimodal inspection (sampled keyframes, or direct MP4 if local extraction unavailable)
        gemini_video = {"evaluated": False, "is_ai_generated": False, "is_manipulated": False, "suspected_model": None, "frame_findings": [], "temporal_findings": [], "confidence": None, "summary": ""}
        gemini = GeminiService()
        meta_ctx = {**mp4_meta, "filename": filename, "c2pa_detected": prov_res.get("c2pa_detected")}
        if frames:
            gemini_video = gemini.analyze_video_frames([jb for _, jb in frames], meta_ctx)
        else:
            gemini_video = gemini.analyze_video_file(file_path, meta_ctx)

        if gemini_video.get("suspected_model"):
            suspected_models.append(gemini_video["suspected_model"])
            suspected_models = list(dict.fromkeys(suspected_models))

        # ── 4. Build Forensic Indicators & Limitations ──
        indicators = []
        limitations = []

        if ai_signatures:
            for sig in ai_signatures:
                indicators.append({"type": "ai_video_model_signature", "status": "detected", "description": sig})

        if gemini_video.get("evaluated"):
            for f_obs in gemini_video.get("frame_findings", []):
                indicators.append({"type": "frame_level_ai_detection", "status": "evaluated", "description": f"Frame AI Check: {f_obs}"})
            for t_obs in gemini_video.get("temporal_findings", []):
                indicators.append({"type": "temporal_deepfake_detection", "status": "evaluated", "description": f"Temporal Check: {t_obs}"})

        for fa in frame_temporal.get("frame_anomalies", []):
            indicators.append({"type": "frame_ela_anomaly", "status": "warning", "description": fa})
        for ta in frame_temporal.get("temporal_anomalies", []):
            indicators.append({"type": "temporal_inconsistency", "status": "warning", "description": ta})

        has_camera_provenance = bool(mp4_meta.get("camera_brand") or (prov_res.get("c2pa_detected") and not prov_res.get("is_ai_generated")))
        if mp4_meta.get("camera_brand"):
            indicators.append({
                "type": "source_provenance",
                "status": "recorded",
                "description": f"Hardware/device provenance indicator: {mp4_meta['camera_brand']} (brand: {mp4_meta.get('major_brand') or 'MP4'})"
            })
        elif mp4_meta.get("editor_tool"):
            indicators.append({
                "type": "source_provenance",
                "status": "reencoded",
                "description": f"Standard media encoder/editor detected: {mp4_meta['editor_tool']}"
            })
        else:
            indicators.append({
                "type": "source_provenance",
                "status": "absent",
                "description": "No hardware camera or verified publisher provenance metadata found in MP4 container"
            })

        if mp4_meta.get("creation_time"):
            indicators.append({"type": "creation_timestamp", "status": "present", "description": f"Container creation timestamp: {mp4_meta['creation_time']}"})

        # Determine Source / Origin Place
        if suspected_models:
            source_place = f"AI Video Generator ({', '.join(suspected_models)})"
        elif mp4_meta.get("camera_brand"):
            source_place = f"Hardware Camera ({mp4_meta['camera_brand']})"
        elif prov_res.get("c2pa_detected"):
            source_place = "C2PA Content Credentials Verified Origin"
        elif mp4_meta.get("editor_tool"):
            source_place = f"Software-Encoded / Re-encoded Video ({mp4_meta['editor_tool']})"
        else:
            source_place = "Unknown / Metadata-Stripped Web or Messaging Origin"

        source_origin = {
            "source_place": source_place,
            "location": mp4_meta.get("location") or "Not embedded in video container",
            "encoder": mp4_meta.get("editor_tool") or (mp4_meta["encoders"][0] if mp4_meta.get("encoders") else None),
            "creation_time": mp4_meta.get("creation_time"),
        }
        indicators.append({
            "type": "source_place",
            "status": "recorded",
            "description": f"Source / Origin Place: {source_place} | Embedded Location: {source_origin['location']}"
        })

        indicators.append({
            "type": "video_metrics",
            "status": "verified",
            "description": (
                f"Format: MP4 ({mp4_meta.get('major_brand') or 'ISO-BMFF'}), "
                f"Resolution: {mp4_meta.get('resolution') or 'Unknown'}, "
                f"Duration: {str(mp4_meta['duration_sec']) + 's' if mp4_meta.get('duration_sec') else 'Unknown'}, "
                f"Frames Sampled: {frame_temporal['frames_analyzed']}, Size: {file_size_kb} KB"
            )
        })

        if frame_temporal["frames_analyzed"] == 0 and not gemini_video.get("evaluated"):
            limitations.append("Keyframe decoding unavailable (install opencv-python or ffmpeg for pixel/temporal frame inspection).")
        if not gemini_video.get("evaluated"):
            limitations.append("Multimodal Gemini Vision video analysis was not run (requires GEMINI_API_KEY).")

        # ── 5. Determine Verdict & Classification ──
        is_ai = bool(ai_signatures or prov_res.get("is_ai_generated") or gemini_video.get("is_ai_generated"))
        is_manipulated = bool(frame_temporal.get("temporal_anomalies") or gemini_video.get("is_manipulated"))

        has_valid_video_stream = bool(mp4_meta.get("duration_sec") and mp4_meta.get("resolution"))

        if is_ai:
            classification = "Potentially AI-generated"
            verdict = "UNVERIFIED"
            confidence = gemini_video.get("confidence") or 0.95
            model_str = ", ".join(suspected_models) if suspected_models else "generative AI video model"
            explanation = (
                f"AI-generated video indicators detected ({model_str}). "
                + (gemini_video.get("summary") or ai_signatures[0] if ai_signatures else "Synthetic generation markers found.")
            )
        elif is_manipulated:
            classification = "Potentially manipulated"
            verdict = "MISLEADING"
            confidence = gemini_video.get("confidence") or 0.86
            reason = (
                gemini_video.get("summary")
                or "; ".join(frame_temporal.get("temporal_anomalies", [])[:2])
                or "Temporal or facial inconsistencies detected across sampled frames."
            )
            explanation = f"Temporal deepfake or video manipulation indicators detected: {reason}"
        elif frame_temporal["frames_analyzed"] == 0 and not gemini_video.get("evaluated") and not has_camera_provenance:
            classification = "Unverified Video (No Frame or Provenance Verification)"
            verdict = "UNVERIFIED"
            confidence = None
            explanation = (
                f"Unable to verify '{filename}'. No hardware camera or C2PA source provenance was found in the MP4 container, "
                "and neither local keyframe decoding (OpenCV/FFmpeg) nor Gemini multimodal video inspection could be completed."
            )
        elif frame_temporal.get("frame_anomalies") and not has_camera_provenance:
            classification = "Unverified Video (Compression / Frame Anomalies)"
            verdict = "UNVERIFIED"
            confidence = 0.65
            explanation = (
                f"Frame-level compression anomalies were detected in '{filename}' without verifiable camera/source provenance "
                f"({frame_temporal['frame_anomalies'][0]})."
            )
        else:
            classification = "No strong manipulation indicators detected"
            verdict = "VERIFIED"
            confidence = gemini_video.get("confidence") or (0.94 if has_camera_provenance else 0.88)
            if gemini_video.get("evaluated") and gemini_video.get("summary"):
                detail_note = gemini_video["summary"]
            elif mp4_meta.get("camera_brand"):
                detail_note = f"Container provenance indicates {mp4_meta['camera_brand']} capture."
            else:
                detail_note = "Sampled keyframes and temporal checks showed consistent frame transitions with no AI or deepfake markers."
            scope_note = (
                f"{frame_temporal['frames_analyzed']} keyframe(s) analyzed"
                if frame_temporal["frames_analyzed"] > 0
                else ("multimodal video stream analyzed" if gemini_video.get("evaluated") else "container provenance verified")
            )
            explanation = f"Video authenticity checks passed for '{filename}' ({scope_note}). {detail_note}"

        return {
            "status": "completed",
            "media_type": "video",
            "filename": filename,
            "format": "MP4",
            "resolution": mp4_meta.get("resolution") or "N/A",
            "duration_sec": mp4_meta.get("duration_sec"),
            "file_size_kb": file_size_kb,
            "frames_analyzed": frame_temporal["frames_analyzed"],
            "extraction_method": extract_info.get("method"),
            "suspected_ai_models": suspected_models,
            "source_origin": source_origin,
            "container_provenance": mp4_meta,
            "classification": classification,
            "verdict": verdict,
            "confidence": confidence,
            "explanation": explanation,
            "indicators": indicators,
            "limitations": limitations,
            "model": {
                "name": "TruthLens Video Forensics Engine",
                "version": "2.0",
                "algorithms": [
                    "Frame-Level AI & ELA Inspection",
                    "Temporal Frame & Face Consistency Check",
                    "AI Video Model Signature Scanner",
                    "MP4 ISO-BMFF & C2PA Provenance Parser"
                ]
            }
        }
