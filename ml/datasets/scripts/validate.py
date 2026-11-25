"""Validate source assets, group duplicates, and export a deterministic YOLO dataset."""

import argparse
import hashlib
import io
import json
import math
import random
import re
import shutil
import tempfile
import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from urllib.parse import quote

import pyarrow.parquet as pq
import yaml
from download import PYRO_SIZES, ROOT
from PIL import Image, ImageOps

CLASSES = {"fire_smoke": ["fire", "smoke"], "accident": ["accident"]}
SPLITS = ("train", "val", "test")
RATIOS = (0.70, 0.15, 0.15)
NEGATIVE_TAGS = {
    "fire_smoke": {"steam", "fog", "sunlight", "reflections"},
    "accident": {"normal_traffic", "parked_vehicles"},
}
MIN_PER_SPLIT = 10
NEAR_DISTANCE = 4


@dataclass(frozen=True)
class Source:
    id: str
    content: bytes
    labels: str
    groups: tuple[str, ...]
    provenance: str
    tags: tuple[str, ...] = ()
    dimensions: tuple[int, int] | None = None


@dataclass
class Sample:
    source: Source
    token: str
    exact: str
    dhash: int
    ahash: int
    labels: tuple
    suffix: str


def parse_yolo(text, classes):
    boxes = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5 or not re.fullmatch(r"\d+", fields[0]):
            raise ValueError("invalid YOLO row")
        category = int(fields[0])
        x, y, width, height = map(float, fields[1:])
        if category >= classes or not all(math.isfinite(v) for v in (x, y, width, height)):
            raise ValueError("invalid class or non-finite coordinates")
        if min(width, height) <= 0 or max(width, height) > 1:
            raise ValueError("invalid box size")
        if not (
            width / 2 - 1e-7 <= x <= 1 - width / 2 + 1e-7
            and height / 2 - 1e-7 <= y <= 1 - height / 2 + 1e-7
        ):
            raise ValueError("box extends outside image")
        row = (category, x, y, width, height)
        if row in boxes:
            raise ValueError("duplicate box")
        boxes.add(row)
    return tuple(sorted(boxes))


def xyxy_to_yolo(boxes, size):
    width, height = size
    return "\n".join(
        f"{category} {(x1 + x2) / (2 * width):.12g} {(y1 + y2) / (2 * height):.12g} "
        f"{(x2 - x1) / width:.12g} {(y2 - y1) / height:.12g}"
        for category, x1, y1, x2, y2 in boxes
    )


def bits(values):
    result = 0
    for value in values:
        result = (result << 1) | bool(value)
    return result


def check_image(content):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(content)) as image:
            suffix = {"JPEG": ".jpg", "PNG": ".png"}.get(image.format)
            if not suffix or getattr(image, "n_frames", 1) != 1:
                raise ValueError("unsupported image format")
            image.verify()
        with Image.open(io.BytesIO(content)) as image:
            oriented = ImageOps.exif_transpose(image).convert("RGB")
            if min(oriented.size) < 16:
                raise ValueError("image smaller than 16 pixels")
            rgb = oriented.tobytes()
            exact = hashlib.sha256(f"{oriented.size}".encode() + rgb).hexdigest()
            gray = oriented.convert("L")
            diffs = list(gray.resize((9, 8), Image.Resampling.LANCZOS).get_flattened_data())
            means = list(gray.resize((8, 8), Image.Resampling.LANCZOS).get_flattened_data())
            dhash = bits(
                diffs[row * 9 + col] > diffs[row * 9 + col + 1]
                for row in range(8)
                for col in range(8)
            )
            total = sum(means)
            ahash = bits(v * 64 >= total for v in means)
            return oriented.size, exact, dhash, ahash, suffix


def pyro_sources(raw):
    for name, expected_size in PYRO_SIZES.items():
        shard = raw / "pyro-sdis" / name
        if not shard.is_file() or shard.stat().st_size != expected_size:
            raise ValueError(f"Missing or incomplete required shard: {shard}")
        parquet = pq.ParquetFile(shard)
        for batch in parquet.iter_batches(batch_size=32):
            for row in batch.to_pylist():
                uid = row["image_name"]
                camera = str(row["camera"] or "").strip()
                partner = str(row["partner"] or "").strip()
                group = (f"pyro:{partner}:{camera}",) if partner and camera else ()
                annotation = row["annotations"]
                tokens = []
                if isinstance(annotation, str):
                    for line in annotation.splitlines():
                        if line.strip():
                            fields = line.split()
                            # Smoke is class zero in this particular release.
                            tokens.append(
                                " ".join(["1", *fields[1:]]) if fields[0] == "0" else "invalid"
                            )
                label = "\n".join(tokens) if isinstance(annotation, str) else "missing"
                tags = (
                    ("publisher_false_positive",)
                    if isinstance(annotation, str) and not annotation.strip()
                    else ()
                )
                yield Source(
                    f"pyro/{uid}", row["image"]["bytes"], label, group, f"pyro-sdis/{name}", tags
                )


def listed_sources(raw, task):
    for row in json.loads((ROOT / "commons.json").read_text()):
        if task not in row["tasks"] or row.get("exclude"):
            continue
        path = raw / "commons" / f"{row['id']}.jpg"
        origin = f"https://commons.wikimedia.org/wiki/File:{quote(row['file'].replace(' ', '_'))}"
        tags = tuple(row.get("tags", []))
        size = tuple(row["size"]) if "size" in row else None
        label = xyxy_to_yolo(row["boxes"], size) if size else ("" if tags else "missing")
        yield Source(
            f"commons/{row['id']}",
            path.read_bytes() if path.is_file() else b"",
            label,
            (f"commons:{row['id']}",),
            origin,
            tags,
            size,
        )


def manifest_sources(raw, manifest):
    """Import independently reviewed sources in explicit source/video/camera groups."""
    with manifest.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            path = (raw / row["image"]).resolve()
            if not path.is_relative_to(raw.resolve()):
                raise ValueError("Manifest image escapes the raw directory")
            groups = tuple(
                row[key] for key in ("capture_group", "source_video", "camera") if row.get(key)
            )
            tags = tuple(row.get("tags", []))
            label = row.get("yolo")
            size = tuple(row["size"]) if "size" in row else None
            if "boxes_xyxy" in row:
                label = xyxy_to_yolo(row["boxes_xyxy"], size)
            if not isinstance(label, str) or (
                not label.strip() and not row.get("negative_confirmed")
            ):
                label = "missing"
            yield Source(
                row["id"],
                path.read_bytes() if path.is_file() else b"",
                label,
                groups,
                row["provenance"],
                tags,
                size,
            )


class Groups:
    def __init__(self):
        self.parents = {}

    def root(self, key):
        parent = self.parents.setdefault(key, key)
        while parent != key:
            key, parent = parent, self.parents[parent]
        return parent

    def join(self, a, b):
        first, second = sorted((self.root(a), self.root(b)))
        self.parents[second] = first


def partitions(value):
    # Five disjoint blocks guarantee a shared block for Hamming distance at most four.
    for index in range(NEAR_DISTANCE + 1):
        start, end = 64 * index // 5, 64 * (index + 1) // 5
        yield index, (value >> start) & ((1 << (end - start)) - 1)


def cluster(samples):
    groups = Groups()
    exact = defaultdict(list)
    buckets = defaultdict(list)
    near_matches = duplicates = conflicts = 0
    for sample_index, sample in enumerate(samples):
        key = sample.token
        for group in sample.source.groups:
            groups.join(f"sample:{key}", f"capture:{group}")
        matched = set()
        for partition in partitions(sample.dhash):
            matched.update(buckets[partition])
        for index in matched:
            other = samples[index]
            if (
                other.exact != sample.exact
                and (sample.dhash ^ other.dhash).bit_count() <= 4
                and (sample.ahash ^ other.ahash).bit_count() <= 8
            ):
                if groups.root(f"sample:{key}") != groups.root(f"sample:{other.token}"):
                    near_matches += 1
                groups.join(f"sample:{key}", f"sample:{other.token}")
        if exact[sample.exact]:
            first = exact[sample.exact][0]
            groups.join(f"sample:{key}", f"sample:{samples[first].token}")
        else:
            for partition in partitions(sample.dhash):
                buckets[partition].append(sample_index)
        exact[sample.exact].append(sample_index)
    kept = []
    for indexes in exact.values():
        if len({samples[index].labels for index in indexes}) > 1:
            conflicts += len(indexes)
            continue
        kept.append(samples[indexes[0]])
        duplicates += len(indexes) - 1
    return kept, groups, duplicates, conflicts, near_matches


def split_groups(samples, groups, seed):
    grouped = defaultdict(list)
    for sample in samples:
        grouped[groups.root(f"sample:{sample.token}")].append(sample)
    rng = random.Random(seed)
    ranked = sorted(grouped)
    rng.shuffle(ranked)
    features = {}
    for key, rows in grouped.items():
        features[key] = Counter(
            category for row in rows for category in ({box[0] for box in row.labels} or {-1})
        )
    frequency = Counter(category for histogram in features.values() for category in histogram)
    ranked.sort(key=lambda key: (min(frequency[c] for c in features[key]), -len(grouped[key])))
    totals = Counter()
    for histogram in features.values():
        totals.update(histogram)
    counts = {split: Counter() for split in SPLITS}
    grouping = {}
    for key in ranked:
        histogram = features[key]
        chosen = max(
            enumerate(SPLITS),
            key=lambda pair: (
                sum(100 / frequency[c] for c in histogram if not counts[pair[1]][c]),
                sum(
                    (RATIOS[pair[0]] - counts[pair[1]][c] / totals[c]) * n / len(grouped[key])
                    for c, n in histogram.items()
                ),
                -pair[0],
            ),
        )[1]
        counts[chosen].update(histogram)
        grouping[key] = chosen
    return grouping


def prepare(raw, output, task, seed, manifests, include_pyro):
    if output.exists():
        raise ValueError(f"Output already exists: {output}. Use a new output directory.")
    sources = list(listed_sources(raw, task))
    if task == "fire_smoke" and include_pyro:
        sources = chain(sources, pyro_sources(raw))
    sources = chain(sources, *(manifest_sources(raw, path) for path in manifests))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        stage = Path(scratch)
        assets = stage / "assets"
        assets.mkdir()
        samples = []
        invalid = []
        seen = set()
        for source in sources:
            try:
                if source.id in seen or not source.groups or not source.provenance:
                    raise ValueError("missing grouping/provenance or duplicate sample ID")
                seen.add(source.id)
                size, exact, dhash, ahash, suffix = check_image(source.content)
                if source.dimensions and size != source.dimensions:
                    raise ValueError("annotation dimensions differ from decoded image")
                labels = parse_yolo(source.labels, len(CLASSES[task]))
            except (
                ValueError,
                OSError,
                Image.DecompressionBombError,
                Image.DecompressionBombWarning,
            ) as exc:
                invalid.append({"sample": source.id, "reason": str(exc)})
                continue
            token = hashlib.sha256(source.id.encode()).hexdigest()
            (assets / token).write_bytes(source.content)
            # Keep large source bytes on disk after validation.
            item = Source(source.id, b"", "", source.groups, source.provenance, source.tags)
            samples.append(Sample(item, token, exact, dhash, ahash, labels, suffix))
        samples.sort(key=lambda sample: sample.source.id)
        kept, groups, exact_removed, conflicts, near_clusters = cluster(samples)
        assignments = split_groups(kept, groups, seed)
        export = stage / "export"
        export.mkdir()
        stats = {
            key: {
                "images": 0,
                "negatives": 0,
                "class_images": Counter(),
                "class_boxes": Counter(),
                "negative_tags": Counter(),
                "groups": 0,
            }
            for key in SPLITS
        }
        for split in SPLITS:
            (export / "images" / split).mkdir(parents=True)
            (export / "labels" / split).mkdir(parents=True)
        artifacts = {}
        with (export / "manifest.jsonl").open("w", encoding="utf-8") as manifest:
            for sample in kept:
                key = groups.root(f"sample:{sample.token}")
                split = assignments[key]
                image = f"images/{split}/{sample.token}{sample.suffix}"
                label = f"labels/{split}/{sample.token}.txt"
                shutil.move(assets / sample.token, export / image)
                label_text = "".join(" ".join(map(str, row)) + "\n" for row in sample.labels)
                (export / label).write_text(label_text, encoding="utf-8")
                for name in (image, label):
                    with (export / name).open("rb") as file:
                        artifacts[name] = hashlib.file_digest(file, "sha256").hexdigest()
                manifest.write(
                    json.dumps(
                        {
                            "id": sample.source.id,
                            "image": image,
                            "label": label,
                            "split": split,
                            "capture_groups": sample.source.groups,
                            "cluster": key,
                            "provenance": sample.source.provenance,
                            "tags": sample.source.tags,
                        }
                    )
                    + "\n"
                )
                counters = stats[split]
                counters["images"] += 1
                if not sample.labels:
                    counters["negatives"] += 1
                    counters["negative_tags"].update(sample.source.tags)
                classes = [CLASSES[task][row[0]] for row in sample.labels]
                counters["class_boxes"].update(classes)
                counters["class_images"].update(set(classes))
        for split in SPLITS:
            stats[split]["groups"] = sum(value == split for value in assignments.values())
        blockers = [
            f"{split} has fewer than {MIN_PER_SPLIT} images for {name}"
            for split in SPLITS
            for name in CLASSES[task]
            if stats[split]["class_images"][name] < MIN_PER_SPLIT
        ]
        blockers.extend(
            f"{split} has fewer than {MIN_PER_SPLIT} negatives or 3 groups"
            for split in SPLITS
            if stats[split]["negatives"] < MIN_PER_SPLIT or stats[split]["groups"] < 3
        )
        covered = {tag for counts in stats.values() for tag in counts["negative_tags"]}
        blockers.extend(
            f"Missing reviewed negative category: {tag}"
            for tag in sorted(NEGATIVE_TAGS[task] - covered)
        )
        report = {
            "task": task,
            "validation_passed": not blockers,
            "blockers": blockers,
            "seed": seed,
            "validated": len(samples),
            "invalid": invalid,
            "exact_removed": exact_removed,
            "exact_label_conflicts_removed": conflicts,
            "near_group_merges": near_clusters,
            "exported": len(kept),
            "splits": stats,
        }
        config = {key: f"images/{key}" for key in SPLITS}
        config["names"] = dict(enumerate(CLASSES[task]))
        (export / "data.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
        for name in ("data.yaml", "manifest.jsonl"):
            artifacts[name] = hashlib.sha256((export / name).read_bytes()).hexdigest()
        report["artifacts"] = artifacts
        (export / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        export.rename(output)
    print(
        json.dumps({k: v for k, v in report.items() if k not in {"artifacts", "invalid"}}, indent=2)
    )
    return not blockers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=CLASSES)
    parser.add_argument("--raw", type=Path, default=ROOT / "raw")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=613)
    parser.add_argument("--manifest", type=Path, action="append", default=[])
    parser.add_argument(
        "--commons-only", action="store_true", help="Audit the small Commons subset"
    )
    args = parser.parse_args()
    return (
        0
        if prepare(
            args.raw, args.output, args.task, args.seed, args.manifest, not args.commons_only
        )
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(main())
