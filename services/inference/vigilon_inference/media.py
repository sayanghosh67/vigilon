import os
import subprocess
import warnings
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageOps

from .stream import Stream, annotate, good_fps

MAX_IMAGE_PIXELS = 24_000_000
MAX_VIDEO_PIXELS = 8_300_000


def load_image(path):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path) as image:
                if (
                    image.format not in {"JPEG", "PNG", "WEBP", "MPO"}
                    or image.width * image.height > MAX_IMAGE_PIXELS
                ):
                    raise ValueError("Unsupported image type or dimensions")
                if os.getenv("VIGILON_LOW_MEMORY") == "1":
                    # Request scaled JPEG decoding before pixel allocation.
                    image.draft("RGB", (1280, 1280))
                    image.thumbnail((1280, 1280))
                rgb = np.array(ImageOps.exif_transpose(image).convert("RGB"))
    except (OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("Invalid image") from exc
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def inspect_image(engine, path, options):
    frame = load_image(path)
    detections, model_latency, elapsed = engine.infer(
        frame, options.size, options.confidence, road_context=options.road_context
    )
    height, width = frame.shape[:2]
    return frame, {
        "width": width,
        "height": height,
        "latency_ms": elapsed,
        "model_latency_ms": model_latency,
        "detections": [asdict(item) for item in detections],
        "events": [],
    }


def video_suffix(header):
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return ".mp4"
    if header[:4] == bytes.fromhex("1a45dfa3"):
        return ".webm"
    if header[:4] == b"RIFF" and header[8:12] == b"AVI ":
        return ".avi"
    if header[:4] == b"OggS":
        return ".ogv"
    raise ValueError("Expected MP4, MOV, WebM, MKV, AVI or Ogg video")


def inspect_video(engine, path, options, duration=30, output=None, *, collect_frames=True):
    if output is None:
        return analyze_video(engine, path, options, duration, collect_frames=collect_frames)
    with TemporaryDirectory(prefix="vigilon-encode-") as directory:
        intermediate = Path(directory) / "frames.mp4"
        result = analyze_video(
            engine, path, options, duration, intermediate, collect_frames=collect_frames
        )
        thread_limit = ["-threads", "1"] if os.getenv("VIGILON_LOW_MEMORY") == "1" else []
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-nostdin",
                "-loglevel",
                "error",
                "-y",
                *thread_limit,
                "-i",
                str(intermediate),
                *thread_limit,
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
            timeout=180,
            capture_output=True,
        )
        return result


def analyze_video(engine, path, options, duration, output=None, *, collect_frames=True):
    if os.getenv("VIGILON_LOW_MEMORY") == "1":
        capture = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])
    else:
        capture = cv2.VideoCapture(str(path))
    writer = None
    try:
        source_fps = capture.get(cv2.CAP_PROP_FPS)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not capture.isOpened() or not good_fps(source_fps):
            raise ValueError("Cannot open video or determine its frame rate")
        if not 0 < width * height <= MAX_VIDEO_PIXELS:
            raise ValueError("Unsupported video dimensions")
        stream = Stream(engine, options, source_fps)
        target_fps = min(source_fps, options.fps)
        rows = []
        latencies = []
        events = Counter()
        frame_number = 0
        while frame_number / source_fps < duration:
            ok, frame = capture.read()
            if not ok:
                break
            timestamp = frame_number / source_fps
            frame_number += 1
            if timestamp + 1e-8 < len(latencies) / target_fps:
                continue
            row = stream.process(frame, timestamp)
            latencies.append(row["latency_ms"])
            events.update(event["type"] for event in row["events"])
            if collect_frames:
                rows.append(row)
            if output is not None:
                if writer is None:
                    writer = cv2.VideoWriter(
                        str(output),
                        cv2.VideoWriter_fourcc(*"mp4v"),
                        target_fps,
                        (frame.shape[1], frame.shape[0]),
                    )
                    if not writer.isOpened():
                        raise RuntimeError("MP4 encoder unavailable")
                writer.write(annotate(frame, row, options.zones))
        if not latencies:
            raise ValueError("Video contained no readable frames")
        return {
            "source_fps": source_fps,
            "requested_analysis_fps": options.fps,
            "frames_processed": len(latencies),
            "duration_limit_seconds": duration,
            "median_latency_ms": median(latencies),
            "event_counts": dict(events),
            "frames": rows,
        }
    finally:
        capture.release()
        if writer is not None:
            writer.release()
