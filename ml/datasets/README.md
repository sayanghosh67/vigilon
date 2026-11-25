# Dataset preparation

From the repository root with Python 3.11:

```sh
python -m pip install -r ml/datasets/requirements.txt
python ml/datasets/scripts/download.py pyro
python ml/datasets/scripts/download.py commons
python ml/datasets/scripts/download.py dota
python ml/datasets/scripts/validate.py fire_smoke --output ml/datasets/prepared/fire_smoke
python ml/datasets/scripts/validate.py accident --output ml/datasets/prepared/accident
python ml/datasets/scripts/temporal.py audit-dota --output ml/datasets/prepared/dota_metadata
```

The downloader caches files under `raw` and checks known byte counts and SHA-256. Partial success produces a receipt and a nonzero exit code. The detector validator writes the audit bundle and exits with code 2 when training remains blocked. Use a fresh output directory to repeat an export.

## Approved additional data

Pass one or more `--manifest` JSONL files to the detector validator. Each row needs a unique `id`, `image` relative to `--raw`, `provenance`, and at least one verified `capture_group`, `source_video`, or `camera`. Use globally namespaced identifiers. Related records must share their known source or camera identifier. Supply normalized `yolo` text or `boxes_xyxy` rows in the form `[class_id, left, top, right, bottom]`, with `size` supplied as `[width, height]`. Confirm empty labels with `negative_confirmed: true`. Apply hard-negative tags only after review.

The temporal importer accepts JSONL with clip `id`, ordered frame paths in `frames`, native `fps`, `source_video`, optional `camera`, `provenance`, and inclusive `event` frame indexes or `event: null` with `negative_confirmed: true`. Paths are relative to `--raw`. Review collision versus near-miss labels before import.

```sh
python ml/datasets/scripts/temporal.py prepare --manifest approved-clips.jsonl \
  --output ml/datasets/prepared/accident_temporal
```

For combined spatial and temporal evaluation, use disjoint source videos across the two corpora or preserve the same held-out source groups in both. The exporters create folds independently.

See [sources](DATASET_SOURCES.md) and the [measured report](DATASET_REPORT.md). The notebooks require a passing validation receipt and check the inventory and SHA-256 of the entire export.
