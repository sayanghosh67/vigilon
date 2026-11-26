# AI inference verification

Fresh benchmark on 26 November 2026. Eleven public still-image samples per device configuration, with road context enabled to observe unwanted candidates. Runtime verified each loaded checkpoint against the pinned SHA-256. The registry declares third-party weights, architectures, licenses and sources in `ml/registry/pretrained.json`. No independent training or aggregate accuracy estimate was performed.

CPU median pipeline 366.3 ms. Automatic device median 408.3 ms. Auto used Apple MPS for COCO and CPU ONNX Runtime for the other two models.

| Sample | CPU latency | Actual detections (confidence) | Observation |
|---|---:|---|---|
| campfire | 370 ms | person 0.304, fire 0.377, fire 0.359 | Fire boxes, plus an apparent false person box. |
| house-fire | 431 ms | car 0.882, person 0.811, person 0.716, truck 0.409, truck 0.404, person 0.378, person 0.332 | Missed visible fire. |
| steam | 361 ms | None | No boxes. |
| fog | 365 ms | car 0.915, smoke 0.357, road_accident_moderate_candidate 0.548 | False smoke and road-candidate boxes. |
| traffic | 366 ms | car 0.836, car 0.831, car 0.789, car 0.782, car 0.470, car 0.346, car 0.275, car 0.272, car 0.253, road_accident_severe_candidate 0.420 | Normal traffic produced a road candidate. |
| parked | 366 ms | car 0.903, car 0.763, truck 0.758, car 0.619, car 0.435, road_accident_moderate_candidate 0.652 | False accident candidate. |
| reflections | 370 ms | person 0.543, car 0.512, car 0.363, car 0.265 | Person and vehicle boxes; review of reflected objects needed. |
| crash | 401 ms | person 0.821, car 0.797, person 0.449, road_accident_severe_candidate 0.769 | Severe candidate, not a confirmed accident. |
| smoke-1 | 379 ms | None | Missed smoke. |
| smoke-2 | 360 ms | smoke 0.505 | Smoke detected. |
| smoke-3 | 357 ms | smoke 0.425 | Smoke detected. |

OpenCV pedestrian video: 24 sampled frames, 373.0 ms median, and 12 person tracks. Events were {'restricted_zone': 6, 'road_accident_candidate': 1}. One road candidate in this normal scene is a false alarm.

The browser webcam test replayed a public Pyro-SDIS still frame as camera input. The live UI returned a smoke box at 0.59. The physical camera was not used. Raw per-box results, provenance, timings and annotated outputs are under `audit/test-results/`. Memory peaks were not instrumented.
