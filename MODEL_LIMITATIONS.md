# Model limitations

VIGILON uses third-party pretrained detectors. No custom VIGILON weights exist, and custom training is optional research.

Real local tests found a false smoke detection in fog, a missed house fire, and false road candidate detections in normal footage. A road or vehicle-stopping candidate is evidence for human review. Movement observations describe normalized image-plane displacement. The application does not report calibrated physical vehicle speed. See the [measurement protocol and observations](services/inference/VERIFICATION.md) and [model registry](MODEL_REGISTRY.md).
