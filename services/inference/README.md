# VIGILON inference service

This service runs pretrained object detectors with FastAPI, PyTorch, ONNX Runtime, OpenCV, and ByteTrack. It uses pinned publisher artifacts and does not require the Phase 3 datasets, a Kaggle account, or a training run.

## Install and start

From the repository root on macOS, use Python 3.11 or newer. The pinned OpenCV wheel used for the verified setup requires macOS 15 or newer.

```sh
python3.11 -m venv services/inference/.venv
services/inference/.venv/bin/python -m pip install -r services/inference/requirements.txt
export PYTHONPATH=services/inference
PY=services/inference/.venv/bin/python
"$PY" -m vigilon_inference.registry
"$PY" -m uvicorn vigilon_inference.api:app --host 127.0.0.1 --port 8010 --no-proxy-headers
```

For Linux CPU-only installations, install PyTorch and torchvision from the official CPU wheel index before the requirements command.

```sh
services/inference/.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.13.0 torchvision==0.28.0
```

For Compose, run the same registry acquisition command on the host, set a strong `VIGILON_INFERENCE_TOKEN` in the environment, and start the optional profile.

```sh
docker compose --profile inference up --build inference
```

The service requires the token on non-loopback requests and on all media and catalogue requests when the variable is set. Send it as `Authorization: Bearer <token>`. Keep the inference service on the private side of the application and use `--no-proxy-headers` for direct service traffic.

The default `VIGILON_DEVICE=auto` selects CUDA, MPS, or CPU in that order for YOLO11n. If automatic acceleration fails during inference, YOLO11n retries on CPU. Choose `cpu`, `mps`, or `cuda` explicitly to require that device. On Apple Silicon the fixed-shape ONNX models use CPU. To run ONNX on a compatible CUDA installation, replace the CPU ONNX Runtime wheel with a CUDA-enabled build compatible with the host CUDA libraries. The service checks for the CUDA provider and otherwise uses CPU. The optional Compose profile uses CPU.

## HTTP API

| Endpoint            | Result                                                                                                                            |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `GET /health/live`  | Process liveness.                                                                                                                 |
| `GET /health/ready` | HTTP 200 when required models are loaded. Lists model availability and effective devices.                                         |
| `GET /v1/models`    | Publisher catalogue and live availability.                                                                                        |
| `POST /v1/image`    | Raw image body. Returns boxes and scores. Set `annotated=true` to include a base64 JPEG.                                          |
| `POST /v1/video`    | Raw video body. Returns sampled frames, boxes, tracks, persistent review events, and timings. Set `annotated=true` to return MP4. |

```sh
curl --fail http://127.0.0.1:8010/health/ready
curl --fail -H 'Content-Type: application/octet-stream' \
  --data-binary @fire.jpg 'http://127.0.0.1:8010/v1/image?annotated=true'
curl --fail -H 'Content-Type: application/octet-stream' \
  --data-binary @road.mp4 'http://127.0.0.1:8010/v1/video?seconds=12&options=%7B%22road_context%22%3Atrue%7D'
```

The URL-encoded `options` parameter accepts the same JSON used by the CLI. `size` is the YOLO11n input size and must be a multiple of 32 between 320 and 1280. Firewatch and Road Anomaly use their publisher-fixed 640 and 608 pixel resolutions. `fps` limits sampled frames. Video timestamps use the source's nominal frame rate. The service accepts image uploads up to 20 MiB and video uploads up to 100 MiB, 60 seconds and 900 requested samples per video job. Each process handles one media job at a time. Long streams should use a separately scheduled worker.

All boxes use pixel coordinates in `[x1,y1,x2,y2]` order. Scores come directly from the model output. Track IDs are local to a video or webcam session. Spatial NMS removes overlapping detections of the same class. ByteTrack links retained boxes across frames. The persistence timer emits one review event per track and zone, or hazard track, until it clears and rearms. Image calls return detections without temporal review events.

## CLI and webcam

```sh
"$PY" -m vigilon_inference.cli image fire.jpg --annotated fire-annotated.jpg
"$PY" -m vigilon_inference.cli video road.mp4 --options options.json \
  --seconds 15 --annotated road-annotated.mp4 --json road-events.json
"$PY" -m vigilon_inference.cli webcam 0 --seconds 30
```

For webcam use a local graphical session, grant the terminal camera access if the OS requests it, and press **q** to exit. Example options:

```json
{
  "size": 640,
  "fps": 3,
  "confidence": 0.25,
  "persistence": 1.0,
  "rearm": 2.0,
  "road_context": true,
  "zones": [
    {
      "name": "Restricted driveway",
      "polygon": [
        [0.15, 0.35],
        [0.85, 0.35],
        [0.85, 0.92],
        [0.15, 0.92]
      ],
      "labels": ["person", "car", "truck"]
    }
  ]
}
```

Zone entry uses the tracked box's bottom center. Road candidate inference is opt-in via `road_context` because the checkpoint is scene-specific. If the road model is unavailable or disabled, set both `road_context` and `motion_fallback` to enable background-motion review candidates on fixed-camera video. Use `VIGILON_ACCIDENT=0` for the service or `--no-accident` for the CLI to disable the checkpoint intentionally. Motion candidates carry no model confidence and do not assert a collision. Review all candidates before dispatch.

See [model registry](../../MODEL_REGISTRY.md), [verification](VERIFICATION.md), and [development roadmap](../../DEVELOPMENT_ROADMAP.md).

For fixed road cameras, set `stopping_candidates` and `road_context` to true to observe vehicles that moved and then remained stationary. Tune `stop_seconds`, `stop_motion_window`, `movement_threshold`, and `stationary_threshold` for the camera view. Displacement uses normalized frame coordinates. A stop is a review candidate because normal congestion, signals, and parking can produce similar behavior.

## Registered RTSP sources

Set `VIGILON_CAMERA_CONFIG` on the inference process to the path of an operator-only JSON secret file. Keys use `PROPERTY_UUID/STREAM_REFERENCE`. Each value is the approved RTSP URL for that key. The runtime requires a numeric RFC 1918 IPv4 address and explicit port. Keep credentials out of source control and mount the file read-only. Apply a network egress firewall that allows only approved camera addresses and ports, including after RTSP redirects.

Register a camera using the matching property and stream reference, then select it in Live Monitor. Unconfigured sources return an explicit status. The service retries disconnected sources with backoff and resets tracking after reconnection. The registered-source path has no verified physical camera run in this environment.
