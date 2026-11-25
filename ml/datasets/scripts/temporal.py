"""Audit DoTA annotations or prepare independently reviewed temporal clips."""

import argparse
import hashlib
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from download import ROOT
from validate import SPLITS, Sample, Source, check_image, cluster, split_groups


def audit_dota(raw, output):
    folder = raw / "dota"
    metadata = {
        split: json.loads((folder / f"metadata_{split}.json").read_text())
        for split in ("train", "val")
    }
    if set(metadata["train"]) & set(metadata["val"]):
        raise ValueError("Duplicate DoTA clip identifiers between source metadata files")
    expected = metadata["train"] | metadata["val"]
    seen = set()
    valid, invalid, source_folds = [], [], defaultdict(set)
    with ZipFile(folder / "DoTA_annotations.zip") as archive:
        for member in sorted(archive.namelist()):
            path = PurePosixPath(member)
            if path.parts[:1] != ("annotations",) or path.suffix != ".json":
                continue
            clip = path.stem
            source, index = clip.rsplit("_", 1)
            try:
                row = json.loads(archive.read(member))
                summary = expected[clip]
                if clip in seen or row["video_name"] != clip or not index.isdigit():
                    raise ValueError("invalid or duplicate clip identifier")
                seen.add(clip)
                count = row["num_frames"]
                start, end = row["anomaly_start"], row["anomaly_end"]
                if any(
                    row[key] != summary[key]
                    for key in (
                        "video_start",
                        "video_end",
                        "num_frames",
                        "anomaly_start",
                        "anomaly_end",
                    )
                ):
                    raise ValueError("source index and annotation disagree")
                if (
                    row["video_end"] - row["video_start"] + 1 != count
                    or int(index) != row["video_start"]
                ):
                    raise ValueError("inconsistent source frame interval")
                if (
                    not 0 <= start < count
                    or not start <= end <= count
                    or len(row["labels"]) != count
                ):
                    raise ValueError("invalid anomaly interval or frame count")
                boxes = 0
                for frame_id, frame in enumerate(row["labels"]):
                    if frame["frame_id"] != frame_id:
                        raise ValueError("frame index gap or duplication")
                    for obj in frame["objects"]:
                        x1, y1, x2, y2 = obj["bbox"]
                        if not all(map(math.isfinite, (x1, y1, x2, y2))) or x1 >= x2 or y1 >= y2:
                            raise ValueError("invalid annotation geometry")
                        boxes += 1
                fold = "train" if clip in metadata["train"] else "val"
                source_folds[source].add(fold)
                valid.append(
                    {
                        "clip": clip,
                        "source_video": source,
                        "upstream_fold": fold,
                        "anomaly_type": row["accident_name"],
                        "start_frame": start,
                        "end_frame_source": end,
                        "ends_at_clip_boundary": end == count,
                        "frame_count": count,
                        "boxes": boxes,
                        "upstream_ignore": row["ignore"],
                    }
                )
            except (ValueError, KeyError, TypeError) as exc:
                invalid.append({"clip": clip, "reason": str(exc)})
    for missing in sorted(set(expected) - seen):
        invalid.append({"clip": missing, "reason": "no matching frame annotation document"})
    report = {
        "validation_passed": False,
        "blockers": [
            "DoTA media are absent from this annotation-only audit",
            "Anomaly labels include behaviors other than confirmed collisions",
        ],
        "metadata_clips": len(expected),
        "audited_clips": len(valid),
        "annotation_frame_rows": sum(row["frame_count"] for row in valid),
        "object_boxes": sum(row["boxes"] for row in valid),
        "ends_at_clip_boundary": sum(row["ends_at_clip_boundary"] for row in valid),
        "upstream_ignored_clips": sum(row["upstream_ignore"] for row in valid),
        "anomaly_types": Counter(row["anomaly_type"] for row in valid),
        "source_videos_in_both_upstream_folds": sum(
            len(folds) > 1 for folds in source_folds.values()
        ),
        "invalid_clips": invalid,
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / "dota_metadata.jsonl").write_text("".join(json.dumps(row) + "\n" for row in valid))
    write_report(output, report)


def write_report(output, report):
    (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            {key: value for key, value in report.items() if key != "invalid_clips"}, indent=2
        )
    )


def check_clip(row, raw):
    clip_id = row["id"]
    video = row["source_video"]
    provenance = row["provenance"]
    fps = row["fps"]
    if not all(isinstance(value, str) and value for value in (clip_id, video, provenance)):
        raise ValueError("missing clip ID, source video or provenance")
    if not isinstance(fps, (int, float)) or not math.isfinite(fps) or not 1 <= fps <= 120:
        raise ValueError("invalid FPS")
    frames = [(raw / name).resolve() for name in row["frames"]]
    if len(frames) < 16 or len(set(frames)) != len(frames):
        raise ValueError("at least 16 distinct ordered frame paths are required")
    interval = row["event"]
    if interval is not None:
        start, end = interval
        if not (type(start) is int and type(end) is int and 0 <= start <= end < len(frames)):
            raise ValueError("invalid event frame interval")
    elif row.get("negative_confirmed") is not True:
        raise ValueError("negative clip requires explicit review")
    groups = [f"video:{video}"]
    if row.get("camera"):
        groups.append(f"camera:{row['camera']}")
    samples, file_digests = [], []
    for i, frame in enumerate(frames):
        if not frame.is_relative_to(raw.resolve()):
            raise ValueError("frame escapes raw directory")
        content = frame.read_bytes()
        _, exact, dhash, ahash, suffix = check_image(content)
        uid = hashlib.sha256(f"{clip_id}/{i}".encode()).hexdigest()
        # A label is used here only to balance the clip-level split.
        synthetic_labels = ((0,),) if interval is not None else ()
        samples.append(
            Sample(
                Source(uid, b"", "", tuple(groups), provenance),
                uid,
                exact,
                dhash,
                ahash,
                synthetic_labels,
                suffix,
            )
        )
        file_digests.append(hashlib.sha256(content).hexdigest())
    return frames, samples, file_digests


def prepare(raw, output, manifest):
    accepted, invalid, seen, samples = [], [], set(), []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        try:
            if row["id"] in seen:
                raise ValueError("duplicate clip ID")
            seen.add(row["id"])
            files, fingerprints, digests = check_clip(row, raw)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            invalid.append({"clip": row.get("id"), "reason": str(exc)})
            continue
        accepted.append((row, files, fingerprints, digests))
        samples.extend(fingerprints)
    _, groups, _, _, near = cluster(samples)
    sequences = defaultdict(list)
    for item in accepted:
        sequences[tuple(sample.exact for sample in item[2])].append(item)
    deduplicated = []
    for copies in sequences.values():
        labels = {(tuple(item[0]["event"] or []), item[0]["fps"]) for item in copies}
        if len(labels) != 1:
            invalid.extend(
                {"clip": item[0]["id"], "reason": "duplicate clip has conflicting labels"}
                for item in copies
            )
            continue
        deduplicated.append(copies[0])
    removed = len(accepted) - len(deduplicated)
    accepted = deduplicated
    assignments = split_groups([data[2][0] for data in accepted], groups, 613)
    output.mkdir(parents=True, exist_ok=False)
    stats = {split: Counter() for split in SPLITS}
    artifacts = {}
    independent = defaultdict(set)
    with (output / "clips.jsonl").open("w", encoding="utf-8") as handle:
        for row, files, fingerprints, digests in accepted:
            representative = fingerprints[0]
            split = assignments[groups.root(f"sample:{representative.token}")]
            paths = []
            for i, (file, sample, digest) in enumerate(
                zip(files, fingerprints, digests, strict=True)
            ):
                name = f"frames/{split}/{representative.token}/{i:06d}{sample.suffix}"
                target = output / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
                artifacts[name] = digest
                paths.append(name)
            exported = row | {"frames": paths, "split": split}
            handle.write(json.dumps(exported) + "\n")
            kind = "normal" if row["event"] is None else "collision"
            stats[split][kind] += 1
            independent[split, kind].add(groups.root(f"sample:{representative.token}"))
    artifacts["clips.jsonl"] = hashlib.sha256((output / "clips.jsonl").read_bytes()).hexdigest()
    blockers = [
        f"{split} needs 10 reviewed {kind} clips across 3 independent groups"
        for split in SPLITS
        for kind in ("normal", "collision")
        if stats[split][kind] < 10 or len(independent[split, kind]) < 3
    ]
    report = {
        "task": "accident_temporal",
        "validation_passed": not blockers,
        "blockers": blockers,
        "splits": stats,
        "near_group_merges": near,
        "duplicate_clips_removed": removed,
        "invalid_clips": invalid,
        "artifacts": artifacts,
    }
    write_report(output, report)
    return 0 if not blockers else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["audit-dota", "prepare"])
    parser.add_argument("--raw", type=Path, default=ROOT / "raw")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if args.action == "audit-dota":
        audit_dota(args.raw, args.output)
        return 0
    if args.manifest is None:
        parser.error("prepare requires --manifest")
    return prepare(args.raw, args.output, args.manifest)


if __name__ == "__main__":
    raise SystemExit(main())
