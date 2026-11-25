"""Repeatable smoke test on the locally acquired, licensed Phase 3 media."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import cv2
from vigilon_inference.engine import Engine
from vigilon_inference.media import inspect_image, inspect_video
from vigilon_inference.registry import ROOT, checksum
from vigilon_inference.stream import Options, Zone, annotate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    prepared = ROOT / "ml/datasets/prepared/fire_smoke"
    commons = ROOT / "ml/datasets/raw/commons"
    video = ROOT / "ml/datasets/work/pretrained-verification/vtest.avi"
    expected = "45cddc9490be69345cbdab64ca583be65987e864ca408038e648db99e10516cf"
    if checksum(video) != expected:
        raise ValueError("OpenCV example checksum mismatch")

    smoke_rows = []
    for line in (prepared / "manifest.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["split"] != "test" or not row["id"].startswith("pyro/"):
            continue
        labels = (prepared / row["label"]).read_text().splitlines()
        if any(label.startswith("1 ") for label in labels):
            area = max(
                float(parts[3]) * float(parts[4])
                for label in labels
                if (parts := label.split())[0] == "1"
            )
            smoke_rows.append((-area, row["id"], row))
    # Choose three smoke frames by annotated box area from distinct cameras, before inference.
    smoke = []
    used = set()
    for _, _, row in sorted(smoke_rows):
        group = row["capture_groups"][0]
        if group not in used:
            used.add(group)
            smoke.append(row)
        if len(smoke) == 3:
            break
    items = [
        (name, commons / f"{name}.jpg", name)
        for name in (
            "campfire",
            "house-fire",
            "steam",
            "fog",
            "traffic",
            "parked",
            "reflections",
            "crash",
        )
    ]
    items.extend(
        (f"smoke-{i}", prepared / row["image"], row["id"]) for i, row in enumerate(smoke, 1)
    )

    options = Options(road_context=True)
    benchmarks = {}
    for mode in ("auto", "cpu"):
        engine = Engine(mode)
        if not engine.ready or "road-anomaly" not in engine.fixed:
            raise RuntimeError("This verification requires the three pinned weights")
        inspect_image(engine, items[0][1], options)  # warm up on actual licensed media
        frame_stats = defaultdict(list)
        rows = []
        for name, path, provenance in items:
            frame, row = inspect_image(engine, path, options)
            display = annotate(frame, row)
            scale = min(1.0, 1000 / max(display.shape[:2]))
            if scale < 1:
                display = cv2.resize(
                    display, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
                )
            if not cv2.imwrite(str(args.output / f"{mode}-{name}.jpg"), display):
                raise OSError(f"Could not save annotation: {name}")
            for key, value in row["model_latency_ms"].items():
                frame_stats[key].append(value)
            rows.append({"asset": name, "provenance": provenance, "sha256": checksum(path), **row})
        benchmarks[mode] = {
            "devices": {row["id"]: row["device"] for row in engine.catalogue()},
            "per_model_median_ms": {model: median(values) for model, values in frame_stats.items()},
            "median_pipeline_ms": median(row["latency_ms"] for row in rows),
            "images": rows,
        }
        if mode == "auto":
            zone = Zone(
                name="Verification area",
                polygon=[(0, 0), (1, 0), (1, 1), (0, 1)],
                labels=["person"],
            )
            summary = inspect_video(
                engine,
                video,
                Options(fps=3, persistence=1.0, zones=[zone], road_context=True),
                8,
                args.output / "pedestrians-annotated.mp4",
            )
            summary["track_counts"] = dict(
                Counter(
                    {
                        label: len(
                            {
                                det["track_id"]
                                for frame in summary["frames"]
                                for det in frame["detections"]
                                if det["label"] == label and det["track_id"]
                            }
                        )
                        for label in {
                            det["label"]
                            for frame in summary["frames"]
                            for det in frame["detections"]
                        }
                    }
                )
            )
            benchmarks["video"] = summary
    (args.output / "verification.json").write_text(
        json.dumps(benchmarks, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
