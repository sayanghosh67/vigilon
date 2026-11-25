# VIGILON model registry

All loaded weights are third-party pretrained models. The [runtime catalogue](ml/registry/pretrained.json) pins the release assets and SHA-256 digests. The [custom VIGILON manifest](ml/registry/models.json) contains zero trained models. The inference service lists effective devices and availability at `/health/ready` and `/v1/models`.

## Verified releases

| Model and version                                                                               | Architecture and service classes                                                         | License                                                                    | Availability and measured median                                                                    |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| [Firewatch v0.1.0](https://github.com/leskoont/firewatch/releases/tag/v0.1.0)                   | YOLO11s, smoke and fire, 640 px ONNX                                                     | AGPL-3.0, including publisher-declared model terms                         | Loaded on ONNX CPU. 157.1 ms in the auto run and 157.5 ms in the CPU-only run.                      |
| [Ultralytics YOLO11n, assets v8.3.0](https://github.com/ultralytics/assets/releases/tag/v8.3.0) | YOLO11n COCO detector. Service exposes person, bicycle, car, motorcycle, bus, and truck. | AGPL-3.0 or Ultralytics Enterprise license                                 | Loaded on MPS and CPU. 58.3 ms on MPS and 36.8 ms on CPU.                                           |
| [Road Anomaly v0.1.0](https://github.com/LdDl/road-anomaly-detection/releases/tag/v0.1.0)       | YOLOv8s, moderate and severe accident candidates, 608 px ONNX                            | AGPL-3.0 declared by checkpoint metadata. The upstream tool itself is MIT. | Loaded on ONNX CPU. 179.1 ms in the auto run and 180.5 ms in the CPU-only run. Road context opt-in. |

Measurements are warmed, batch-one end-to-end model calls on Apple M1. See the [verification method and findings](services/inference/VERIFICATION.md). These timings describe the local hardware and sample set. CUDA execution was untested.

| Local checkpoint                               | SHA-256                                                            |
| ---------------------------------------------- | ------------------------------------------------------------------ |
| `ml/weights/pretrained/firewatch-yolo11s.onnx` | `1ab25ae6a26e711542e5b5e9670611476719532bc00ef1bd1a1657c01f24c2b4` |
| `ml/weights/pretrained/yolo11n.pt`             | `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1` |
| `ml/weights/pretrained/best_small608.onnx`     | `df3a60f5086e531ce440354576af89818f4f8c31c7b7e294de0e7952b36f597c` |

The two community models use publisher-pinned ONNX assets. The only PyTorch checkpoint loaded is from the official Ultralytics release. The release downloader refuses a checksum mismatch. [Firewatch model terms](https://github.com/leskoont/firewatch#license) · [Ultralytics licensing](https://www.ultralytics.com/license) · [Road model metadata and limitations](https://github.com/LdDl/road-anomaly-detection/releases/tag/v0.1.0).

The road publisher describes the weight as specific to its example footage. VIGILON emits review candidates and observed false positives in ordinary scenes. If the optional model is disabled or unavailable, callers can opt in to fixed-camera motion candidates for human review.
