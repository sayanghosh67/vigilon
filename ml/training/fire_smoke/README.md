# Phase 4 · Fire and smoke training

## Launch on Kaggle

1. Complete and rerun Phase 3 for fire and smoke. Confirm the following command succeeds from the repository root. The currently audited export fails this step.

   ```sh
   python ml/datasets/scripts/training_gate.py fire_smoke ml/datasets/prepared/fire_smoke
   ```

2. Attach three private inputs to the Kaggle notebook. Preserve any notices and permissions associated with the media, and adjust the notebook path variables if Kaggle uses different mount paths.

   | Input                       | Expected layout                                                                                                                                                       |
   | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Repository code             | `/kaggle/input/vigilon-code/vigilon/ml/…`, including the training module and Phase 3 gate.                                                                            |
   | Passing Phase 3 export      | `/kaggle/input/vigilon-phase3/fire_smoke/`, with the exact validated inventory, including `validation.json`, `data.yaml`, `manifest.jsonl`, `images/`, and `labels/`. |
   | Independent recorded videos | `/kaggle/input/vigilon-fire-smoke-videos/`, containing `videos.jsonl` and the referenced video files.                                                                 |

3. Import [the Phase 4 notebook](../../notebooks/phase4_train_fire_smoke_yolo11s.ipynb). In Settings, select a CUDA GPU accelerator and enable Internet access. Run the configuration, dependency, and preflight cells. Review the sample montage before starting.
4. Set `RUN_TRAINING = True` in the configuration cell. Set a unique `MODEL_VERSION` for each new run. Use **Save Version → Save & Run All** to execute and preserve notebook outputs. The initial run uses 50 epochs, a configurable upper limit, 640 px images, CUDA AutoBatch at 60% memory, patience 12, and seed 613. Use an integer batch if a fixed batch is needed.
5. From the completed version's Output tab, download **both** trained checkpoints. Check their SHA-256 values against `checkpoints` in the generated report. From the repository root, place the files at `ml/weights/fire_smoke/best.pt` and `ml/weights/fire_smoke/last.pt`. Keep the measured report, plots, and effective training arguments with the run. Register a model version only after reviewing the measured results and checkpoint digest.

The pretrained input is the [official YOLO11s release asset](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11s.pt). The notebook checks the published asset size and the SHA-256 measured from the release download before loading it. See [YOLO11](https://docs.ultralytics.com/models/yolo11/) and [Kaggle GPU setup](https://www.kaggle.com/docs/notebooks).

## Video manifest

Use one JSON object per recorded clip. Provide these fields:

| Field                  | Meaning                                                                                                                                                           |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`, `file`, `sha256` | Unique slug, path relative to the media root, and SHA-256 of the video file.                                                                                      |
| `capture_groups`       | The globally consistent camera, source video, or duplicate-cluster identifiers. These must exclude groups used for training and validation.                       |
| `label`                | `positive` for a confirmed fire or smoke event, or `negative` after reviewing the entire clip.                                                                    |
| `tags`                 | Scene and hard-negative categories. Use `normal` for ordinary negative footage and one or more of `steam`, `fog`, `sunlight`, and `reflections` where applicable. |
| `source`, `rights`     | Recorded footage provenance and the permission or license reference.                                                                                              |

Supply positive, normal negative, and hard-negative clips. Together the held-out image and clip inputs must cover all four difficult-negative categories. For reproducible false alarms per hour, use constant-frame-rate files and retain the original recording's capture-group ID when transcoding.

## Expected run outputs

The run writes into `/kaggle/working/<MODEL_VERSION>/`. It produces `weights/fire_smoke/best.pt`, `weights/fire_smoke/last.pt`, `training_report.json`, `run_config.json`, `pip-freeze.txt`, training samples, the framework's resolved training arguments and training curves, a held-out PR plot, a confusion matrix and CSV, negative-image metrics, and recorded-video metrics and alert previews. ONNX export is verified with ONNX Checker and a CPU ONNX Runtime forward pass when available. Its status is recorded separately.

Held-out detector precision and recall come from the pinned validator's best mean-F1 point. Macro F1 averages class F1 values. Confusion uses 0.25 confidence and 0.50 matching IoU. Negative-scene predictions use 0.25 confidence and 0.70 NMS IoU. Video false-alarm episodes count runs of at least three consecutive detection frames in clips reviewed as entirely negative. CUDA latency excludes decoding, excludes warm-up frames from the timer, and includes preprocessing, model inference, and postprocessing. No false-alarm rate is inferred from positive clips.
