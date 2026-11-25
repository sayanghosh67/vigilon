"""Fetch only checksum-pinned publisher artifacts. No caller-supplied models are loaded."""

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
CATALOGUE = ROOT / "ml/registry/pretrained.json"
WEIGHTS = Path(os.getenv("VIGILON_WEIGHTS", ROOT / "ml/weights/pretrained"))


def models():
    return json.loads(CATALOGUE.read_text(encoding="utf-8"))["models"]


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def ensure_verified(path, model):
    if checksum(path) != model["sha256"]:
        raise ValueError(f"Checksum mismatch: {path.name}")


def acquire(model):
    target = WEIGHTS / model["filename"]
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        ensure_verified(target, model)
        return target
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as output:
        temporary = Path(output.name)
    try:
        with urlopen(model["url"], timeout=120) as source, temporary.open("wb") as sink:
            shutil.copyfileobj(source, sink, length=1024 * 1024)
        ensure_verified(temporary, model)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def main():
    required_failed = False
    for model in models():
        try:
            print(f"{model['id']}: {acquire(model)}")
        except (OSError, ValueError) as error:
            print(f"{model['id']}: unavailable ({error})")
            required_failed |= model["required"]
    return int(required_failed)


if __name__ == "__main__":
    raise SystemExit(main())
