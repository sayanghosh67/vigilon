"""Kaggle workflow for the Phase 4 VIGILON fire and smoke detector."""

import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

CLASS_NAMES = {0: "fire", 1: "smoke"}
HARD_NEGATIVES = {"steam", "fog", "sunlight", "reflections"}
SPLITS = {"train", "val", "test"}
SEED = 613
IMGSZ = 640
CONF = 0.25
NMS_IOU = 0.70
ALERT_FRAMES = 3
ASSET = "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11s.pt"
ASSET_SIZE = 19313732
ASSET_SHA256 = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"
AUGMENTATION = {
    "hsv_h": 0.01,
    "hsv_s": 0.35,
    "hsv_v": 0.25,
    "degrees": 3.0,
    "translate": 0.08,
    "scale": 0.25,
    "fliplr": 0.5,
    "flipud": 0.0,
    "mosaic": 0.5,
    "close_mosaic": 10,
    "mixup": 0.0,
    "copy_paste": 0.0,
}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def dataset_inputs(root, gate):
    import yaml

    root = root.resolve()
    receipt = gate(root, "fire_smoke")
    config = yaml.safe_load((root / "data.yaml").read_text(encoding="utf-8"))
    if config.get("names") != CLASS_NAMES:
        raise ValueError("Expected class 0=fire and 1=smoke")
    for split in SPLITS:
        if config.get(split) != f"images/{split}":
            raise ValueError(f"Unexpected {split} path in validated data.yaml")
    entries = defaultdict(list)
    group_splits = defaultdict(set)
    receipt_images = {name for name in receipt["artifacts"] if name.startswith("images/")}
    receipt_labels = {name for name in receipt["artifacts"] if name.startswith("labels/")}
    images, labels = set(), set()
    with (root / "manifest.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            split = row["split"]
            image, label = Path(row["image"]), Path(row["label"])
            if (
                split not in SPLITS
                or image.parent.as_posix() != f"images/{split}"
                or label.parent.as_posix() != f"labels/{split}"
                or image.stem != label.stem
                or label.suffix != ".txt"
                or image.as_posix() in images
                or label.as_posix() in labels
                or not row["capture_groups"]
                or not row["cluster"]
            ):
                raise ValueError(f"Invalid or duplicate manifest row: {row.get('id')}")
            images.add(image.as_posix())
            labels.add(label.as_posix())
            for group in (*row["capture_groups"], row["cluster"]):
                group_splits[group].add(split)
            entries[split].append(row)
    if images != receipt_images or labels != receipt_labels:
        raise ValueError("Sample manifest differs from validation inventory")
    if any(len(splits) > 1 for splits in group_splits.values()):
        raise ValueError("Capture or duplicate cluster occurs across folds")
    for split in SPLITS:
        counts = Counter()
        for row in entries[split]:
            content = (root / row["label"]).read_text(encoding="utf-8").strip()
            counts.update({int(line.split()[0]) for line in content.splitlines() if line.strip()})
            if not content:
                counts[-1] += 1
        if any(counts[key] < 10 for key in (-1, 0, 1)):
            raise ValueError(
                f"Insufficient independently validated class/negative coverage in {split}"
            )
    return root, config, entries, group_splits


def video_inputs(root, seen_groups):
    root = root.resolve()
    manifest = root / "videos.jsonl"
    rows = []
    seen_ids, seen_files, seen_hashes = set(), set(), set()
    with manifest.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            clip_id = row["id"]
            path = (root / row["file"]).resolve()
            groups = row.get("capture_groups")
            if (
                not isinstance(clip_id, str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", clip_id)
                or clip_id in seen_ids
                or path in seen_files
                or not path.is_relative_to(root)
                or not path.is_file()
                or not isinstance(groups, list)
                or not groups
                or not all(isinstance(group, str) and group.strip() for group in groups)
                or row.get("label") not in {"negative", "positive"}
                or not row.get("source")
                or not row.get("rights")
                or not isinstance(row.get("tags"), list)
            ):
                raise ValueError(f"Invalid video manifest entry: {clip_id}")
            if set(groups) & seen_groups:
                raise ValueError(f"Video overlaps a train/validation capture group: {clip_id}")
            actual = digest(path)
            if actual != row["sha256"] or actual in seen_hashes:
                raise ValueError(f"Video checksum mismatch or duplicate: {clip_id}")
            seen_ids.add(clip_id)
            seen_files.add(path)
            seen_hashes.add(actual)
            rows.append(row | {"path": path})
    negatives = [row for row in rows if row["label"] == "negative"]
    if (
        not any(row["label"] == "positive" for row in rows)
        or not any("normal" in row["tags"] for row in negatives)
        or not any(set(row["tags"]) & HARD_NEGATIVES for row in negatives)
    ):
        raise ValueError(
            "Provide recorded positive, normal negative, and difficult negative footage"
        )
    return rows, digest(manifest)


def preview(root, rows, output, count=12):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from PIL import Image, ImageOps

    categories = {-1: [], 0: [], 1: []}
    labels = {}
    for row in rows:
        path = root / row["label"]
        boxes = [line.split() for line in path.read_text(encoding="utf-8").splitlines() if line]
        labels[row["id"]] = boxes
        for category in {int(box[0]) for box in boxes} or {-1}:
            categories[category].append(row)
    rng = random.Random(SEED)
    chosen = {}
    for candidates in categories.values():
        for row in rng.sample(candidates, min(count // 3, len(candidates))):
            chosen[row["id"]] = row
    fig, axes = plt.subplots(math.ceil(len(chosen) / 3), 3, squeeze=False, figsize=(12, 9))
    for axis in axes.flat:
        axis.set_axis_off()
    for axis, row in zip(axes.flat, chosen.values()):
        with Image.open(root / row["image"]) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        axis.imshow(image)
        width, height = image.size
        names = []
        for value, x, y, w, h in labels[row["id"]]:
            x, y, w, h = map(float, (x, y, w, h))
            name = CLASS_NAMES[int(value)]
            names.append(name)
            axis.add_patch(
                Rectangle(
                    ((x - w / 2) * width, (y - h / 2) * height),
                    w * width,
                    h * height,
                    fill=False,
                    linewidth=2,
                    edgecolor="orange" if name == "fire" else "cyan",
                )
            )
        axis.set_title(", ".join(sorted(set(names))) or "negative")
    fig.tight_layout()
    fig.savefig(output, dpi=130, bbox_inches="tight")
    plt.close(fig)


def environment():
    import torch
    import torchvision

    if sys.version_info < (3, 11) or not torch.cuda.is_available():
        raise RuntimeError("A Kaggle CUDA GPU and Python 3.11 or newer are required")
    gpu = torch.cuda.get_device_properties(0)
    # Validate real allocation and execution, not only device discovery.
    sample = torch.tensor([[0.0, 0.0, 1.0, 1.0]], device="cuda:0")
    scores = torch.ones(1, device="cuda:0")
    if torchvision.ops.nms(sample, scores, NMS_IOU).numel() != 1:
        raise RuntimeError("The CUDA torchvision NMS probe failed")
    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "ultralytics",
            "torch",
            "torchvision",
            "opencv-python",
            "PyYAML",
            "numpy",
            "Pillow",
        )
    }
    if versions["ultralytics"] != "8.4.218" or versions["PyYAML"] != "6.0.3":
        raise RuntimeError("Install the pinned Phase 4 dependencies")
    return {
        "packages": versions,
        "python": platform.python_version(),
        "cuda": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version(),
        "gpu": gpu.name,
        "gpu_memory_bytes": gpu.total_memory,
    }


def fetch_base(output):
    path = output / "yolo11s.pt"
    temp = output / "yolo11s.download"
    try:
        with urlopen(ASSET, timeout=180) as response, temp.open("wb") as target:
            shutil.copyfileobj(response, target)
        if temp.stat().st_size != ASSET_SIZE or digest(temp) != ASSET_SHA256:
            raise ValueError("Official checkpoint does not match the verified release asset")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def inspections(model, root, test, output, predict):
    negatives = []
    for row in test:
        if not (root / row["label"]).stat().st_size:
            negatives.append(row)
    categories = defaultdict(Counter)
    for index in range(0, len(negatives), 8):
        chunk = negatives[index : index + 8]
        results = model.predict(
            source=[str(root / row["image"]) for row in chunk], stream=True, batch=8, **predict
        )
        for row, result in zip(chunk, results, strict=True):
            detected = set(map(int, result.boxes.cls.cpu().tolist()))
            for category in {"all", *row["tags"]}:
                categories[category]["images"] += 1
                categories[category]["images_with_false_detection"] += bool(detected)
                for class_id, name in CLASS_NAMES.items():
                    categories[category][f"images_with_false_{name}"] += class_id in detected
    summary = {}
    for category, values in sorted(categories.items()):
        summary[category] = dict(values) | {
            "false_positive_image_rate": values["images_with_false_detection"] / values["images"]
        }
    write_json(output / "negative_images.json", summary)
    return summary


def video_benchmark(model, videos, output, predict):
    import cv2
    import numpy as np
    import torch

    summaries = []
    for row in videos:
        cap = cv2.VideoCapture(str(row["path"]))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        latency, detected_frames, alarms, consecutive = [], 0, 0, 0
        previews = 0
        warmed = False
        try:
            if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
                raise ValueError(f"Cannot decode video or determine nominal FPS: {row['id']}")
            while (item := cap.read())[0]:
                frame = item[1]
                if not warmed:
                    for _ in range(5):
                        model.predict(source=frame, **predict)
                    torch.cuda.synchronize(0)
                    warmed = True
                torch.cuda.synchronize(0)
                start = time.perf_counter()
                result = model.predict(source=frame, **predict)[0]
                torch.cuda.synchronize(0)
                latency.append(1000 * (time.perf_counter() - start))
                detected = bool(len(result.boxes))
                detected_frames += detected
                consecutive = consecutive + 1 if detected else 0
                if consecutive == ALERT_FRAMES:
                    alarms += 1
                    if previews < 3:
                        path = output / f"{row['id']}-alert-{alarms:03}.jpg"
                        if not cv2.imwrite(str(path), result.plot()):
                            raise OSError(f"Cannot write inference preview: {path}")
                        previews += 1
        finally:
            cap.release()
        if not latency or (frame_count > 0 and len(latency) < int(frame_count) - 1):
            raise ValueError(f"Empty or partially decoded video: {row['id']}")
        duration = len(latency) / fps
        item = {
            "id": row["id"],
            "label": row["label"],
            "tags": row["tags"],
            "sha256": row["sha256"],
            "source": row["source"],
            "rights": row["rights"],
            "decoded_frames": len(latency),
            "nominal_fps": fps,
            "nominal_duration_seconds": duration,
            "detected_frames": detected_frames,
            "alert_episodes": alarms,
            "median_latency_ms": float(np.median(latency)),
            "p95_latency_ms": float(np.percentile(latency, 95)),
            "mean_latency_ms": float(np.mean(latency)),
        }
        if row["label"] == "negative":
            item.update(false_alarm_episodes=alarms, false_alarms_per_hour=alarms * 3600 / duration)
        summaries.append(item)
    negative = [row for row in summaries if row["label"] == "negative"]
    episodes = sum(row["false_alarm_episodes"] for row in negative)
    hours = sum(row["nominal_duration_seconds"] for row in negative) / 3600
    summary = {
        "videos": summaries,
        "negative_hours": hours,
        "false_alarm_episodes": episodes,
        "negative_false_alarms_per_hour": episodes / hours,
    }
    write_json(output / "recorded_video_metrics.json", summary)
    return summary


def detector_metrics(metrics):
    box = metrics.box
    stats = {}
    for index, category in enumerate(box.ap_class_index):
        p, r, ap50, ap = map(float, box.class_result(index))
        stats[CLASS_NAMES[int(category)]] = {
            "precision": p,
            "recall": r,
            "f1": 2 * p * r / (p + r) if p + r else 0.0,
            "mAP50": ap50,
            "mAP50-95": ap,
        }
    if set(stats) != set(CLASS_NAMES.values()):
        raise ValueError("Held-out evaluation omitted a class")
    return {
        key: sum(row[key] for row in stats.values()) / len(stats)
        for key in next(iter(stats.values()))
    }, stats


def save_confusion(metrics, output):
    matrix = metrics.confusion_matrix.matrix
    names = ["fire", "smoke", "background"]
    with (output / "confusion_matrix.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["predicted / true", *names])
        writer.writerows([name, *map(int, row)] for name, row in zip(names, matrix, strict=True))


def export_onnx(checkpoint, sample, output):
    import numpy as np
    from ultralytics import YOLO

    try:
        import onnx
        import onnxruntime

        path = Path(
            YOLO(str(checkpoint)).export(
                format="onnx",
                imgsz=IMGSZ,
                batch=1,
                opset=17,
                dynamic=False,
                simplify=False,
                device="cpu",
                nms=False,
            )
        )
        graph = onnx.load(str(path))
        onnx.checker.check_model(graph)
        session = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        outputs = session.run(None, {session.get_inputs()[0].name: sample})
        if not outputs or not all(np.isfinite(array).all() for array in outputs):
            raise ValueError("ONNX Runtime output is empty or non-finite")
        return {
            "file": path.relative_to(output).as_posix(),
            "sha256": digest(path),
            "output_shapes": [list(array.shape) for array in outputs],
            "onnx": onnx.__version__,
            "onnxruntime": onnxruntime.__version__,
        }
    except Exception as exc:
        checkpoint.with_suffix(".onnx").unlink(missing_ok=True)
        return {"export_error": f"{type(exc).__name__}: {exc}"}


def run(
    *,
    dataset,
    video_root,
    output,
    gate,
    model_version,
    epochs=50,
    max_epochs=100,
    batch=0.60,
    patience=12,
    enable_onnx=True,
):
    root, config, entries, group_splits = dataset_inputs(dataset, gate)
    seen = {group for group, splits in group_splits.items() if splits & {"train", "val"}}
    videos, video_digest = video_inputs(video_root, seen)
    if (
        not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", model_version)
        or not 1 <= epochs <= max_epochs
        or patience < 1
        or not (type(batch) is int and batch >= 1 or type(batch) is float and 0 < batch < 1)
    ):
        raise ValueError("Invalid version, epochs, patience, or batch")
    hard_tags = {tag for row in videos if row["label"] == "negative" for tag in row["tags"]}
    hard_tags.update(
        tag
        for row in entries["test"]
        if not (root / row["label"]).stat().st_size
        for tag in row["tags"]
    )
    if not HARD_NEGATIVES <= hard_tags:
        raise ValueError(f"Held-out negatives missing tags: {sorted(HARD_NEGATIVES - hard_tags)}")
    runtime = environment()
    verify_video_decoding(videos)
    output = output.resolve()
    if output.is_relative_to(root):
        raise ValueError("Run output must be outside the validated dataset")
    output.mkdir(parents=True, exist_ok=False)

    with tempfile.TemporaryDirectory(prefix="vigilon-fire-smoke-") as directory:
        return execute(
            root,
            config,
            entries,
            videos,
            video_digest,
            output,
            Path(directory),
            model_version,
            epochs,
            max_epochs,
            batch,
            patience,
            enable_onnx,
            runtime,
        )


def verify_video_decoding(videos):
    import cv2

    for row in videos:
        capture = cv2.VideoCapture(str(row["path"]))
        try:
            fps = capture.get(cv2.CAP_PROP_FPS)
            if (
                not capture.isOpened()
                or not math.isfinite(fps)
                or fps <= 0
                or not capture.read()[0]
            ):
                raise ValueError(f"Unreadable evaluation video: {row['id']}")
        finally:
            capture.release()


def execute(
    root,
    config,
    entries,
    videos,
    video_digest,
    output,
    staging,
    model_version,
    epochs,
    max_epochs,
    batch,
    patience,
    enable_onnx,
    runtime,
):
    import yaml
    from PIL import Image, ImageOps
    from ultralytics import YOLO

    preview(root, entries["train"], output / "training_samples.jpg")
    # Ultralytics writes label caches. Keep the immutable Kaggle input untouched and keep test
    # out of the training configuration.
    for split in sorted(SPLITS):
        for kind in ("images", "labels"):
            shutil.copytree(root / kind / split, staging / kind / split)
    config = config | {"path": str(staging)}
    training_yaml = output / "training_data.yaml"
    training_yaml.write_text(yaml.safe_dump({k: v for k, v in config.items() if k != "test"}))
    evaluation_yaml = output / "evaluation_data.yaml"
    evaluation_yaml.write_text(yaml.safe_dump(config))
    base = fetch_base(output)
    model = YOLO(str(base))
    train_args = {
        "data": str(training_yaml),
        "imgsz": IMGSZ,
        "epochs": epochs,
        "batch": batch,
        "patience": patience,
        "seed": SEED,
        "device": 0,
        "deterministic": True,
        "workers": 2,
        "pretrained": True,
        "plots": True,
        "save": True,
        "amp": True,
        "project": str(output),
        "name": "training",
        **AUGMENTATION,
    }
    protocol = {
        "version": model_version,
        "dataset_version": "sha256:" + digest(root / "validation.json"),
        "dataset_manifest_sha256": digest(root / "manifest.jsonl"),
        "video_manifest_sha256": video_digest,
        "architecture": "YOLO11s",
        "pretrained": {"url": ASSET, "sha256": ASSET_SHA256},
        "requested_training_arguments": train_args,
        "max_epochs": max_epochs,
        "operating_confidence": CONF,
        "nms_iou": NMS_IOU,
        "min_alert_frames": ALERT_FRAMES,
        "runtime": runtime,
    }
    write_json(output / "run_config.json", protocol)
    model.train(**train_args)

    weights = output / "weights" / "fire_smoke"
    weights.mkdir(parents=True)
    for name in ("best", "last"):
        src = Path(getattr(model.trainer, name))
        if not src.is_file() or not src.stat().st_size:
            raise RuntimeError(f"Training did not produce {name}.pt")
        shutil.copyfile(src, weights / f"{name}.pt")
    protocol["resolved_batch"] = int(model.trainer.batch_size)
    protocol["epochs_completed"] = int(model.trainer.epoch) + 1
    write_json(output / "run_config.json", protocol)
    checkpoint = weights / "best.pt"
    best = YOLO(str(checkpoint))
    val_kwargs = {
        "data": str(evaluation_yaml),
        "split": "test",
        "imgsz": IMGSZ,
        "batch": 8,
        "device": 0,
        "iou": NMS_IOU,
        "plots": True,
        "project": str(output),
    }
    ap = best.val(**val_kwargs, conf=0.001, name="test_ap")
    macro, classes = detector_metrics(ap)
    operating = best.val(**val_kwargs, conf=CONF, name="test_operating")
    save_confusion(operating, output)
    predict = {"imgsz": IMGSZ, "conf": CONF, "iou": NMS_IOU, "device": 0, "verbose": False}
    report = {
        "measured_at_utc": datetime.now(UTC).isoformat(),
        "run": protocol,
        "held_out": {
            "macro": macro,
            "per_class": classes,
            "precision_recall_f1_basis": "Ultralytics best mean F1 operating point",
            "ap_confidence_floor": 0.001,
            "confusion_matching_iou": 0.5,
            "confusion_confidence": CONF,
        },
        "checkpoints": {f"{name}.pt": digest(weights / f"{name}.pt") for name in ("best", "last")},
    }
    write_json(output / "training_report.json", report)
    report["negative_images"] = inspections(best, root, entries["test"], output, predict)
    write_json(output / "training_report.json", report)
    report["video"] = video_benchmark(best, videos, output, predict)
    write_json(output / "training_report.json", report)
    if enable_onnx:
        import numpy as np

        with Image.open(root / entries["test"][0]["image"]) as source:
            image = ImageOps.exif_transpose(source).convert("RGB").resize((IMGSZ, IMGSZ))
            sample = np.asarray(image, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
        report["onnx"] = export_onnx(checkpoint, sample, output)
    write_json(output / "training_report.json", report)
    (output / "pip-freeze.txt").write_text(
        subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    )
    return report
