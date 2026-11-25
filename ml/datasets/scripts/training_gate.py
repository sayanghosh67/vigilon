"""Require a passing, unchanged dataset export before using a training notebook."""

import argparse
import hashlib
import json
from pathlib import Path


def verify(root: Path, task: str):
    root = root.resolve()
    report = json.loads((root / "validation.json").read_text(encoding="utf-8"))
    if report.get("task") != task or report.get("validation_passed") is not True:
        raise ValueError(f"Training blocked: {report.get('blockers', ['incorrect dataset type'])}")
    artifacts = report["artifacts"]
    required = {"clips.jsonl"} if task == "accident_temporal" else {"data.yaml", "manifest.jsonl"}
    if not required <= artifacts.keys():
        raise ValueError("Validation receipt is incomplete")
    present = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path != root / "validation.json"
    }
    if present != artifacts.keys():
        raise ValueError("Export contents differ from the validation receipt")
    for name, expected in artifacts.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"Unsafe dataset path: {name}")
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                raise ValueError(f"Dataset artifact changed: {name}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["fire_smoke", "accident", "accident_temporal"])
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    verify(args.root, args.task)
    print(f"{args.task} is validated")
