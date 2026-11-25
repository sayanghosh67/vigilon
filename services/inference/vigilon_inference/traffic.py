"""Camera-local movement observations in frame coordinates."""

from collections import deque
from dataclasses import dataclass, field
from math import hypot


@dataclass
class VehicleTrack:
    positions: deque = field(default_factory=deque)
    last_at: float = 0.0
    moved_at: float | None = None


class VehicleMotion:
    def __init__(self, stop_seconds, motion_window, movement, stationary):
        self.stop_seconds = stop_seconds
        self.motion_window = motion_window
        self.movement = movement
        self.stationary = stationary
        self.tracks = {}

    def observe(self, track_id, point, timestamp, max_gap):
        track = self.tracks.get(track_id)
        if track is None or timestamp - track.last_at > max_gap:
            track = self.tracks[track_id] = VehicleTrack()
        track.last_at = timestamp
        track.positions.append((timestamp, point))
        while len(track.positions) > 1 and track.positions[1][0] <= timestamp - self.stop_seconds:
            track.positions.popleft()
        if len(track.positions) < 2:
            return None
        a = track.positions[0][1]
        travelled = max(hypot(x - a[0], y - a[1]) for _, (x, y) in track.positions)
        if travelled >= self.movement:
            track.moved_at = timestamp
        if (
            track.moved_at is None
            or timestamp - track.moved_at > self.motion_window
            or timestamp - track.positions[0][0] < self.stop_seconds
            or travelled > self.stationary
        ):
            return None
        return {
            "method": "previous movement followed by sustained image-plane stationarity",
            "observation_seconds": timestamp - track.positions[0][0],
            "max_normalized_displacement": travelled,
        }

    def expire(self, timestamp, max_gap):
        for key in list(self.tracks):
            if timestamp - self.tracks[key].last_at > max_gap:
                del self.tracks[key]
