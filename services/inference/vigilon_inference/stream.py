import math
from argparse import Namespace
from dataclasses import asdict, dataclass, replace
from time import perf_counter

import cv2
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator
from ultralytics.engine.results import Boxes
from ultralytics.trackers.byte_tracker import BYTETracker

from .engine import VEHICLES
from .traffic import VehicleMotion

VISIBLE_LABELS = VEHICLES | {"person", "fire", "smoke"}


class Zone(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=50, pattern=r"^[a-zA-Z0-9 _-]+$")
    polygon: list[tuple[float, float]] = Field(min_length=3, max_length=32)
    labels: list[str] = Field(default_factory=lambda: sorted(VEHICLES | {"person"}), min_length=1)

    @model_validator(mode="after")
    def valid_zone(self):
        if any(not 0 <= coordinate <= 1 for point in self.polygon for coordinate in point):
            raise ValueError("Zone coordinates must be normalized to 0–1")
        if not set(self.labels) <= VISIBLE_LABELS:
            raise ValueError("Unknown zone label")
        if cv2.contourArea(np.array(self.polygon, dtype=np.float32)) < 1e-6:
            raise ValueError("Zone polygon must enclose an area")
        return self


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")
    size: int = Field(default=640, ge=320, le=1280, multiple_of=32)
    fps: float = Field(default=5, ge=0.5, le=30)
    confidence: float = Field(default=0.25, ge=0.05, le=0.95)
    persistence: float = Field(default=1.0, ge=0, le=30)
    rearm: float = Field(default=2.0, ge=0.1, le=60)
    road_context: bool = False
    motion_fallback: bool = False
    stopping_candidates: bool = False
    stop_seconds: float = Field(default=3.0, ge=0.5, le=30)
    stop_motion_window: float = Field(default=15.0, ge=2, le=120)
    movement_threshold: float = Field(default=0.025, gt=0, le=1)
    stationary_threshold: float = Field(default=0.008, gt=0, le=1)
    zones: list[Zone] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def unique_zones(self):
        names = [zone.name for zone in self.zones]
        if (self.motion_fallback or self.stopping_candidates) and not self.road_context:
            raise ValueError("Traffic heuristics require road_context")
        if self.stationary_threshold >= self.movement_threshold:
            raise ValueError("Stationary threshold must be below movement threshold")
        if self.stop_motion_window <= self.stop_seconds:
            raise ValueError("Movement lookback must exceed stop duration")
        if len(set(names)) != len(names):
            raise ValueError("Zone names must be unique")
        return self


class Tracker:
    def __init__(self, options):
        self.instances = {}
        self.options = Namespace(
            track_high_thresh=options.confidence,
            track_low_thresh=max(0.01, options.confidence / 2),
            new_track_thresh=options.confidence,
            track_buffer=max(2, round(options.fps * options.rearm)),
            match_thresh=0.8,
            fuse_score=True,
        )

    def update(self, detections, shape):
        result = list(detections)
        by_label = {}
        for index, item in enumerate(detections):
            by_label.setdefault(item.label, []).append(index)
            if item.label not in self.instances:
                self.instances[item.label] = BYTETracker(self.options)
        for label, tracker in self.instances.items():
            indexes = by_label.get(label, [])
            data = np.array(
                [[*detections[i].box, detections[i].confidence, 0] for i in indexes],
                dtype=np.float32,
            ).reshape(-1, 6)
            for *_, track_id, _score, _class, index in tracker.update(Boxes(data, shape)):
                i = indexes[int(index)]
                result[i] = replace(result[i], track_id=f"{label}:{int(track_id)}")
        return result


@dataclass
class Activity:
    first_at: float
    last_at: float
    hits: int = 1
    emitted: bool = False


class Persistence:
    def __init__(self, options):
        self.options = options
        self.active = {}

    def update(self, current, timestamp):
        # A gap between observations breaks persistence even if the same track later returns.
        gap = max(2 / self.options.fps, self.options.rearm)
        self.active = {
            key: state for key, state in self.active.items() if timestamp - state.last_at <= gap
        }
        events = []
        for key, event in current.items():
            state = self.active.get(key)
            if state is None:
                state = self.active[key] = Activity(timestamp, timestamp)
            else:
                if timestamp - state.last_at > 2.1 / self.options.fps:
                    if not state.emitted:
                        state.first_at, state.hits = timestamp, 0
                state.last_at = timestamp
                state.hits += 1
            if (
                not state.emitted
                and state.hits >= 2
                and timestamp - state.first_at >= self.options.persistence
            ):
                state.emitted = True
                events.append(
                    {**event, "first_seen_seconds": state.first_at, "timestamp_seconds": timestamp}
                )
        return events


class Stream:
    def __init__(self, engine, options, source_fps=None):
        self.engine = engine
        self.options = options.model_copy(
            update={"fps": min(options.fps, source_fps or options.fps)}
        )
        self.tracker = Tracker(self.options)
        self.persistence = Persistence(self.options)
        self.zones = [(zone, np.asarray(zone.polygon, dtype=np.float32)) for zone in options.zones]
        self.traffic = (
            VehicleMotion(
                options.stop_seconds,
                options.stop_motion_window,
                options.movement_threshold,
                options.stationary_threshold,
            )
            if options.stopping_candidates
            else None
        )
        self.motion = None

    def motion_candidate(self, frame, timestamp):
        # Background subtraction is for fixed cameras. Large scene changes indicate camera motion.
        w, h = 320, 180
        mask = self.motion.apply(cv2.resize(frame, (w, h)))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), dtype=np.uint8))
        if timestamp < 3 or np.count_nonzero(mask) / (w * h) > 0.45:
            return None
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) < 0.015 * w * h:
            return None
        x, y, bw, bh = cv2.boundingRect(largest)
        height, width = frame.shape[:2]
        return [x * width / w, y * height / h, (x + bw) * width / w, (y + bh) * height / h]

    def process(self, frame, timestamp):
        # ByteTrack association can use lower-scoring detections without publishing them.
        start = perf_counter()
        floor = max(0.01, self.options.confidence / 2)
        detections, timing, _ = self.engine.infer(
            frame, self.options.size, floor, road_context=self.options.road_context
        )
        height, width = frame.shape[:2]
        detections = [
            item
            for item in self.tracker.update(detections, (height, width))
            if item.confidence >= self.options.confidence
        ]
        current = {}
        max_gap = 2.1 / self.options.fps
        if self.traffic:
            self.traffic.expire(timestamp, max_gap)
        for item in detections:
            if item.track_id is None:
                continue
            payload = asdict(item)
            if item.label in {"fire", "smoke"} or item.model == "road-anomaly":
                current[item.track_id] = {
                    "type": "road_accident_candidate"
                    if item.model == "road-anomaly"
                    else item.label,
                    "human_review_required": True,
                    "detection": payload,
                }
            x1, y1, x2, y2 = item.box
            point = ((x1 + x2) / 2 / width, y2 / height)
            if self.traffic and item.label in VEHICLES:
                observation = self.traffic.observe(item.track_id, point, timestamp, max_gap)
                if observation:
                    current[("stopping", item.track_id)] = {
                        "type": "vehicle_stopping_candidate",
                        "human_review_required": True,
                        "detection": payload,
                        "observation": observation,
                    }
            for zone, polygon in self.zones:
                if item.label in zone.labels and cv2.pointPolygonTest(polygon, point, False) >= 0:
                    current[(zone.name, item.track_id)] = {
                        "type": "restricted_zone",
                        "zone": zone.name,
                        "human_review_required": True,
                        "detection": payload,
                    }
        motion_box = None
        if self.options.motion_fallback and "road-anomaly" not in timing:
            if self.motion is None:
                self.motion = cv2.createBackgroundSubtractorMOG2(history=100, detectShadows=False)
            motion_box = self.motion_candidate(frame, timestamp)
        if motion_box is not None:
            current["motion"] = {
                "type": "motion_incident_candidate",
                "box": motion_box,
                "human_review_required": True,
                "method": "MOG2 background motion",
            }
        return {
            "width": width,
            "height": height,
            "timestamp_seconds": timestamp,
            "detections": [asdict(item) for item in detections],
            "events": self.persistence.update(current, timestamp),
            "model_latency_ms": timing,
            "latency_ms": (perf_counter() - start) * 1000,
        }


def annotate(frame, payload, zones=()):
    output = frame.copy()
    height, width = frame.shape[:2]
    for zone in zones:
        points = np.asarray([(x * width, y * height) for x, y in zone.polygon], dtype=np.int32)
        cv2.polylines(output, [points], True, (170, 75, 220), 2, cv2.LINE_AA)
        cv2.putText(
            output, zone.name, tuple(points[0]), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (170, 75, 220), 2
        )
    for detection in payload["detections"]:
        x1, y1, x2, y2 = map(round, detection["box"])
        color = (0, 100, 255) if detection["label"] in {"fire", "smoke"} else (65, 220, 110)
        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
        label = f"{detection['label']} {detection['confidence']:.2f}"
        if detection["track_id"]:
            label += f" #{detection['track_id'].rsplit(':', 1)[1]}"
        cv2.putText(output, label, (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    for index, event in enumerate(payload["events"]):
        cv2.putText(
            output,
            event["type"] + " (review)",
            (10, 25 + 23 * index),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (50, 150, 255),
            2,
        )
        if event["type"] == "motion_incident_candidate":
            x1, y1, x2, y2 = map(round, event["box"])
            cv2.rectangle(output, (x1, y1), (x2, y2), (50, 150, 255), 2)
    return output


def good_fps(value):
    return math.isfinite(value) and 0 < value <= 240
