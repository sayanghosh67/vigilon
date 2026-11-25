# VIGILON Phase 3 dataset report

Measured locally on 25 November 2026. **Training is blocked for both models.** The fire/smoke and accident image exports are audit bundles. The DoTA export contains annotation metadata only.

## Model A · Fire and smoke

All four pinned Pyro-SDIS v2 shards were downloaded and their image rows were audited. The combined export retained **12,197 images** from Pyro-SDIS and the Commons pilot.

| Split      | Images | Negative images | Fire images | Smoke images | Fire boxes | Smoke boxes | Independent groups |
| ---------- | -----: | --------------: | ----------: | -----------: | ---------: | ----------: | -----------------: |
| Train      |  8,609 |           1,146 |           1 |        7,462 |          1 |       8,691 |                 62 |
| Validation |  1,794 |             246 |           1 |        1,548 |          1 |       1,629 |                 64 |
| Test       |  1,794 |             246 |           0 |        1,548 |          0 |       1,598 |                 63 |

An image can contain both classes. Validation rejected 26 Pyro-SDIS images with boxes outside image bounds and one non-single-image Commons MPO file. Deduplication removed 155 redundant decoded-pixel copies and excluded all six images involved in exact-pixel annotation conflicts. Near-duplicate detection merged 30 previously separate groups. Hard-negative images include steam, fog, sunlight, and reflections, alongside publisher-identified false positives. A separate fire photo showed aftermath and was excluded during visual screening. The export needs additional separately grouped, annotated flame images across all three splits.

## Model B · Road accident

| Split      | Images | Negative images | Accident images | Accident boxes | Independent groups |
| ---------- | -----: | --------------: | --------------: | -------------: | -----------------: |
| Train      |      4 |               3 |               1 |              1 |                  4 |
| Validation |      1 |               1 |               0 |              0 |                  1 |
| Test       |      1 |               1 |               0 |              0 |                  1 |

The spatial pilot retained six Commons images. One source contains a visible collision aftermath. Reviewed negatives include normal traffic and parked vehicles, as well as steam, fog, sunset light, and reflections. No exact duplicates or near-group merges were found in the pilot. The image validator excluded the MPO input and recorded one source without a usable download. An additional downloaded accident photo was excluded during visual screening because it did not visibly localize the target.

### Temporal annotations

The publisher indexes list 4,677 DoTA clips. The archive audit accepted 4,676 annotation documents containing 477,536 frame records and 170,658 object boxes with structurally valid geometry. One document was excluded because its source frame interval was inconsistent. The audit retained 337 source end markers equal to the clip frame count as terminal boundaries, without asserting an event endpoint beyond the observed footage. Of the structurally valid records, 61 carry the publisher's ignore flag. The audit found **177 source videos spanning both publisher folds** among structurally valid clips.

| DoTA annotation category  | Valid clip records |
| ------------------------- | -----------------: |
| Turning                   |              1,696 |
| Lateral                   |                726 |
| Moving ahead or waiting   |                663 |
| Oncoming                  |                478 |
| Leave to left             |                370 |
| Leave to right            |                361 |
| Pedestrian                |                100 |
| Start, stop or stationary |                 95 |
| Obstacle                  |                 95 |
| Unknown                   |                 92 |

There are **zero validated temporal video clips**. Frame files were absent, so image dimensions, box-to-frame alignment and actual collision labels could not be checked. These anomaly counts are annotation counts, and the bundle is ineligible for training.

## Validation and leakage checks

- Every candidate image in the two exports went through full image decoding. The validator checks every label row for known class, finite normalized coordinates, positive box size, containment, and duplicate geometry. Empty annotations are accepted for publisher-marked negatives or reviewed negatives.
- Exact decoded-pixel hashes remove duplicate images and quarantine conflicting labels. A 64-bit difference hash with Hamming distance at most four and a corroborating average hash group near duplicates. This is a heuristic and may miss edits or different views of the same event.
- Source video, camera, and duplicate links form connected groups before splitting. The final detector manifests had zero capture-group or duplicate-cluster overlap. Pyro-SDIS uses partner and camera IDs. Commons stills use per-capture groups.
- The detector gate requires at least ten positive images per class and ten negatives per split, at least three groups per split, and the specified hard-negative categories across the corpus. These are minimum checks for starting an experiment. The temporal gate requires at least ten confirmed collision clips and ten normal clips per split, across at least three independent groups for each class.
- The notebooks check the validation result and hash every artifact before use. The three notebook files were syntax-checked. No weights were downloaded, initialized for training, or produced, and no training was run.

Local audit receipts and manifests are under **ml/datasets/prepared/**. The raw and prepared media are Git-ignored. See [publisher sources and terms](DATASET_SOURCES.md) and [reproduction instructions](README.md).
