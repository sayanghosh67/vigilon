"""Fetch only the pinned public publisher files used in the Phase 3 audit."""

import argparse
import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PYRO_REVISION = "ebfc02d0cba7f7dfe0623d13bcf0f0aa8a38e3ee"
DOTA_REVISION = "f8f603b8c06a946bc314752947ed480a4f33f82a"
PYRO_SIZES = {
    "train-00000-of-00003.parquet": 366066784,
    "train-00001-of-00003.parquet": 349068852,
    "train-00002-of-00003.parquet": 481398764,
    "val-00000-of-00001.parquet": 121991632,
}


def commons_url(filename):
    key = filename.replace(" ", "_")
    digest = hashlib.md5(key.encode(), usedforsecurity=False).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{quote(key)}"


def files(source):
    if source == "pyro":
        base = f"https://huggingface.co/datasets/pyronear/pyro-sdis/resolve/{PYRO_REVISION}/data"
        return [
            (f"pyro-sdis/{name}", f"{base}/{name}?download=true", size)
            for name, size in PYRO_SIZES.items()
        ]
    if source == "dota":
        base = (
            "https://raw.githubusercontent.com/MoonBlvd/Detection-of-Traffic-Anomaly/"
            f"{DOTA_REVISION}/dataset"
        )
        return [
            (f"dota/{name}", f"{base}/{name}", size)
            for name, size in {
                "DoTA_annotations.zip": 10357806,
                "metadata_train.json": 696987,
                "metadata_val.json": 295463,
            }.items()
        ]
    if source == "commons-video":
        return [
            ("commons-video/chicago.webm", commons_url("Chicago hit and run.webm"), None),
            ("commons-video/normal.ogv", commons_url("Dashcam Recording (urban).ogv"), None),
        ]
    records = json.loads((ROOT / "commons.json").read_text())
    result = []
    for row in records:
        url = commons_url(row["file"])
        if row.get("thumb"):
            filename = url.rsplit("/", 1)[-1]
            url = url.replace("/commons/", "/commons/thumb/") + f"/{row['thumb']}px-{filename}"
        result.append((f"commons/{row['id']}.jpg", url, None))
    return result


def download(raw, entry):
    filename, url, size = entry
    target = raw / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file():
        partial = target.with_suffix(target.suffix + ".download")
        request = Request(url, headers={"User-Agent": "VIGILON-Dataset-Audit/1.0 (local research)"})
        try:
            try:
                response = urlopen(request, timeout=100)
            except HTTPError as exc:
                delay = exc.headers.get("Retry-After", "")
                if exc.code != 429 or not delay.isdigit() or int(delay) > 60:
                    raise
                sleep(int(delay))
                response = urlopen(request, timeout=100)
            with response, partial.open("wb") as output:
                shutil.copyfileobj(response, output, length=1024 * 1024)
            if size is not None and partial.stat().st_size != size:
                raise ValueError(f"Unexpected size for {filename}")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
    if size is not None and target.stat().st_size != size:
        raise ValueError(f"Unexpected size for cached file {target}")
    with target.open("rb") as handle:
        sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
    return {"path": filename, "url": url, "bytes": target.stat().st_size, "sha256": sha256}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["pyro", "dota", "commons", "commons-video"])
    parser.add_argument("--raw", type=Path, default=ROOT / "raw")
    args = parser.parse_args()
    entries = files(args.source)
    prior = json.loads((ROOT / "source_receipts.json").read_text()).get(args.source, [])
    expected = {(row["path"], row["url"]): row["sha256"] for row in prior}

    with ThreadPoolExecutor(max_workers=1 if args.source == "commons" else 4) as pool:
        pending = [pool.submit(download, args.raw, entry) for entry in entries]
        results = []
        errors = []
        for entry, future in zip(entries, pending, strict=True):
            try:
                row = future.result()
                digest = expected.get((row["path"], row["url"]))
                if digest and digest != row["sha256"]:
                    raise ValueError(f"SHA-256 differs from the Phase 3 receipt: {row['path']}")
                results.append(row)
            except (OSError, ValueError) as exc:
                errors.append(f"{entry[0]}: {exc}")
        for error in errors:
            print(error)
    receipt = args.raw / f"{args.source}-receipt.json"
    receipt.write_text(json.dumps(results, indent=2) + "\n")
    print(receipt)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
