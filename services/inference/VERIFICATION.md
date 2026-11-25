# Pretrained inference verification

Measured on an Apple M1 Mac on 25 November 2026. Three publisher weights passed checksum and runtime checks. Real inference ran on 11 images after warming up on the campfire image. Person and vehicle inference ran on both MPS and CPU. The two fixed-shape ONNX models ran on CPU in each configuration.

## Image observations

The benchmark used a 0.25 publication threshold, 640 px for YOLO11n, the pinned ONNX input sizes, and road context enabled to measure false candidates.

| Evaluation item                          | Observed output                                                                               |
| ---------------------------------------- | --------------------------------------------------------------------------------------------- |
| Campfire                                 | Two fire boxes, scores 0.377 and 0.359. One false person box, score 0.304.                    |
| Night house fire                         | No fire or smoke box. The COCO model returned people and vehicles.                            |
| Three smoke images from distinct cameras | Smoke boxes on two, at 0.505 and 0.425. The remaining image had zero smoke boxes.             |
| Fog                                      | One false smoke box at 0.357 and one false moderate accident candidate at 0.548.              |
| Steam                                    | No boxes from the three detectors.                                                            |
| Normal traffic and parked vehicles       | Vehicle boxes. The road model also returned false candidates at 0.420 and 0.652 respectively. |
| Window reflections                       | COCO person and car boxes. No fire, smoke, or road candidate.                                 |
| Real collision aftermath                 | One severe road candidate at 0.769, alongside person and vehicle boxes.                       |

Samples come from [Phase 3's Wikimedia Commons sources](../../ml/datasets/DATASET_SOURCES.md) and [Pyronear Pyro-SDIS](https://huggingface.co/datasets/pyronear/pyro-sdis). The smoke frames were chosen by the largest labeled smoke box across three distinct cameras in the existing audit test split, before inference. Pyro-SDIS is part of the local audit inputs and its separation from third-party model training is unverified. These observations describe a smoke test. The sample is too small and heterogeneous for accuracy estimates.

## Recorded video

The [OpenCV vtest.avi sample](https://github.com/opencv/opencv/blob/4.12.0/samples/data/vtest.avi) is distributed in the [OpenCV source repository](https://github.com/opencv/opencv/blob/4.12.0/LICENSE). The verification processed 24 sampled frames from the first eight seconds of the pedestrian scene, at a requested 3 FPS. ByteTrack assigned 12 distinct person IDs and produced six persistent zone events using a full-frame verification zone. With road context deliberately enabled, one persistent **false accident candidate** fired in this normal scene. The measured median processing latency per sampled frame was 398.3 ms. This timing excludes capture and output encoding.

The local HTTP checks verified readiness, bearer-token enforcement, JPEG and MP4 annotation responses, road opt-in, and tracked video responses. The CLI also processed 18 sampled frames with the road model disabled and the motion fallback enabled. The fallback emitted zero events on that clip.

## Warmed image latency

| Path           | YOLO11n | Firewatch | Road Anomaly | Whole inference call |
| -------------- | ------: | --------: | -----------: | -------------------: |
| MPS + ONNX CPU | 58.3 ms |  157.1 ms |     179.1 ms |             391.3 ms |
| CPU only       | 36.8 ms |  157.5 ms |     180.5 ms |             373.8 ms |

The requested sample rate can exceed delivered throughput. CPU was faster for this configuration and sample. The benchmark reports per-model and end-to-end medians separately.

To reproduce after the [Phase 3 downloads](../../ml/datasets/README.md), download the publisher's clip, then run the benchmark with a fresh output path.

```sh
mkdir -p ml/datasets/work/pretrained-verification
curl -fL https://raw.githubusercontent.com/opencv/opencv/4.12.0/samples/data/vtest.avi \
  -o ml/datasets/work/pretrained-verification/vtest.avi
PYTHONPATH=services/inference services/inference/.venv/bin/python \
  services/inference/scripts/benchmark.py --output ml/datasets/work/pretrained-verification/new-run
```

The local outputs contain JSON measurements, annotated JPEGs, and an annotated MP4 under `ml/datasets/work/pretrained-verification/final/`. Webcam capture, CUDA operation, and Docker runtime remain untested in this environment.
