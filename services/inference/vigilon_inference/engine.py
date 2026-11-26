import ast
import logging
import os
from dataclasses import dataclass
from threading import RLock
from time import perf_counter

import cv2
import numpy as np
import onnxruntime as ort
import torch
from ultralytics import YOLO

from .registry import WEIGHTS, ensure_verified, models

LOG = logging.getLogger(__name__)
VEHICLES = {"bicycle", "car", "motorcycle", "bus", "truck"}
ACCIDENT_LABELS = {
    "moderate": "road_accident_moderate_candidate",
    "severe": "road_accident_severe_candidate",
}


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    box: tuple[float, float, float, float]
    model: str
    track_id: str | None = None


def device_for(selection):
    available = {
        "cpu": True,
        "cuda": torch.cuda.is_available(),
        "mps": torch.backends.mps.is_available(),
    }
    if selection == "auto":
        return next(key for key in ("cuda", "mps", "cpu") if available[key])
    if not available.get(selection):
        raise ValueError(f"Requested device is unavailable: {selection}")
    return selection


def label_map(spec):
    return {int(key): value for key, value in spec["classes"].items()}


class Coco:
    def __init__(self, path, spec):
        self.spec = spec
        # This is the pinned official Ultralytics pickle, verified before this call.
        self.model = YOLO(str(path), task="detect")
        self.names = label_map(spec)
        if any(self.model.names[key] != name for key, name in self.names.items()):
            raise ValueError("Official COCO class assignment mismatch")

    def predict(self, frame, size, threshold, device):
        result = self.model.predict(
            frame,
            imgsz=size,
            classes=list(self.names),
            conf=threshold,
            iou=0.45,
            verbose=False,
            device=device,
            max_det=100,
        )[0]
        return [
            Detection(
                self.names[int(category)], float(score), tuple(map(float, coords)), self.spec["id"]
            )
            for *coords, score, category in result.boxes.data.cpu().numpy()
        ]


class FixedONNX:
    def __init__(self, path, spec, cuda):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        if os.getenv("VIGILON_LOW_MEMORY") == "1":
            options.intra_op_num_threads = 1
            options.enable_cpu_mem_arena = False
            options.enable_mem_pattern = False
            options.add_session_config_entry("session.disable_prepacking", "1")
        providers = ["CPUExecutionProvider"]
        if cuda and "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")
        self.session = ort.InferenceSession(str(path), sess_options=options, providers=providers)
        self.provider = self.session.get_providers()[0]
        self.spec = spec
        self.size = spec["input_size"]
        self.names = label_map(spec)
        self.input = self.session.get_inputs()[0]
        metadata = self.session.get_modelmeta().custom_metadata_map
        declared = ast.literal_eval(metadata.get("names", "{}"))
        if isinstance(declared, dict):
            declared = {int(key): str(value).lower() for key, value in declared.items()}
        if declared != self.names or self.input.shape[1:] != [3, self.size, self.size]:
            raise ValueError(f"Unexpected ONNX class names or shape: {spec['id']}")

    def predict(self, frame, threshold):
        height, width = frame.shape[:2]
        scale = min(self.size / width, self.size / height)
        w, h = round(width * scale), round(height * scale)
        left, top = (self.size - w) // 2, (self.size - h) // 2
        canvas = np.full((self.size, self.size, 3), 114, dtype=np.uint8)
        canvas[top : top + h, left : left + w] = cv2.resize(frame, (w, h))[:, :, ::-1]
        inputs = np.ascontiguousarray(canvas.transpose(2, 0, 1)[None], dtype=np.float32) / 255
        output = self.session.run(None, {self.input.name: inputs})[0]
        if output.ndim != 3 or output.shape[:2] != (1, 4 + len(self.names)):
            raise ValueError("Unexpected dense YOLO ONNX output")
        raw = output[0].T
        class_ids = raw[:, 4:].argmax(axis=1)
        scores = raw[np.arange(len(raw)), 4 + class_ids]
        mask = (scores >= threshold) & np.isfinite(raw).all(axis=1)
        boxes = raw[mask, :4].copy()
        scores, class_ids = scores[mask], class_ids[mask]
        boxes[:, :2] -= boxes[:, 2:] / 2
        found = []
        for category, label in self.names.items():
            indexes = np.flatnonzero(class_ids == category)
            subset = boxes[indexes]
            selected = cv2.dnn.NMSBoxes(
                subset.tolist(),
                scores[indexes].tolist(),
                threshold,
                0.45,
                top_k=100,
            )
            for index in np.asarray(selected).ravel():
                i = indexes[index]
                x, y, w, h = boxes[i]
                coords = np.clip(
                    [
                        (x - left) / scale,
                        (y - top) / scale,
                        (x + w - left) / scale,
                        (y + h - top) / scale,
                    ],
                    [0, 0, 0, 0],
                    [width, height, width, height],
                )
                if coords[2] > coords[0] and coords[3] > coords[1]:
                    found.append(
                        Detection(
                            ACCIDENT_LABELS.get(label, label),
                            float(scores[i]),
                            tuple(map(float, coords)),
                            self.spec["id"],
                        )
                    )
        return sorted(found, key=lambda item: item.confidence, reverse=True)[:100]


class Engine:
    def __init__(self, device="auto", accident=True, defer_road=False):
        self.selection = device
        self.device = device_for(device)
        self.lock = RLock()
        self.coco = None
        self.fixed = {}
        self.status = {}
        for spec in models():
            key = spec["id"]
            self.status[key] = (spec, None)
            path = WEIGHTS / spec["filename"]
            if key == "road-anomaly" and not accident:
                self.status[key] = (spec, "disabled")
                continue
            try:
                ensure_verified(path, spec)
                if key == "road-anomaly" and defer_road:
                    self.status[key] = (spec, "on_demand")
                elif key == "yolo11n-coco":
                    self.coco = Coco(path, spec)
                else:
                    self.fixed[key] = FixedONNX(path, spec, cuda=self.device == "cuda")
            except (OSError, RuntimeError, ValueError, SyntaxError) as exc:
                self.status[key] = (spec, str(exc))
                LOG.warning("Model unavailable: %s", key)
            except Exception:
                self.status[key] = (spec, "Runtime could not initialize this asset")
                LOG.exception("Model could not initialize: %s", key)

    def _load_deferred_road(self):
        """Initialize the optional model from the inference worker on first use."""
        spec, status = self.status["road-anomaly"]
        if status != "on_demand":
            return
        try:
            checkpoint = WEIGHTS / spec["filename"]
            ensure_verified(checkpoint, spec)
            self.fixed["road-anomaly"] = FixedONNX(checkpoint, spec, cuda=self.device == "cuda")
            self.status["road-anomaly"] = (spec, None)
        except Exception:
            self.status["road-anomaly"] = (spec, "unavailable")
            LOG.exception("Could not initialize deferred road model")

    @property
    def ready(self):
        return bool(self.coco and "firewatch" in self.fixed)

    def catalogue(self):
        rows = []
        for key, (spec, error) in self.status.items():
            active = (self.coco if key == "yolo11n-coco" else self.fixed.get(key)) is not None
            device = (
                (self.device if key == "yolo11n-coco" else self.fixed[key].provider)
                if active
                else None
            )
            rows.append(
                {
                    **spec,
                    "available": active,
                    "device": device,
                    "status": "loaded"
                    if active
                    else (error if error in {"disabled", "on_demand"} else "unavailable"),
                }
            )
        return rows

    def infer(self, frame, size=640, threshold=0.25, *, road_context=False):
        if not self.ready:
            raise RuntimeError("Required models unavailable; run the model acquisition command")
        start = perf_counter()
        timing = {}
        with self.lock:
            if road_context:
                self._load_deferred_road()
            tick = perf_counter()
            try:
                result = self.coco.predict(frame, size, threshold, self.device)
            except (RuntimeError, NotImplementedError):
                if self.selection != "auto" or self.device == "cpu":
                    raise
                LOG.warning("Accelerated COCO inference failed; retrying on CPU", exc_info=True)
                self.device = "cpu"
                result = self.coco.predict(frame, size, threshold, self.device)
            timing["yolo11n-coco"] = (perf_counter() - tick) * 1000
            for identifier, model in self.fixed.items():
                if identifier == "road-anomaly" and not road_context:
                    continue
                tick = perf_counter()
                result.extend(model.predict(frame, threshold))
                timing[identifier] = (perf_counter() - tick) * 1000
        return result, timing, (perf_counter() - start) * 1000
