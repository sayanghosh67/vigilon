# VIGILON Phase 4 training report

**Historical research preparation.** No custom training was run. Revised Phase 4 uses [pretrained inference](../../../services/inference/README.md).

- The local GPU is an Apple M1. The CUDA device required by this run was unavailable.
- The Phase 3 gate rejected the local fire/smoke export. The measured number of images with flame annotations is one in train, one in validation, and zero in test. The gate requires at least ten per split.
- No independent, reviewer-labeled recorded video suite was available for this run.
- The official YOLO11s release response was checked and its downloaded bytes hashed without loading the model. This is the transfer-learning input, not a VIGILON checkpoint.
- No training, held-out evaluation, video inference, or ONNX export ran. There are no measured performance metrics or VIGILON checkpoints.

[A measured dataset audit](../../datasets/DATASET_REPORT.md) records the input coverage. [Kaggle instructions](README.md) describe the exact workflow and output locations. A successful run will write its measured metrics and artifact hashes to `training_report.json`.
