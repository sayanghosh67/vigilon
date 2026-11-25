"""Resolve registered RTSP references from an operator-owned local secret file."""

import json
import os
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from urllib.parse import urlsplit

PRIVATE_RANGES = tuple(
    IPv4Network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def camera_target(property_id, reference):
    filename = os.getenv("VIGILON_CAMERA_CONFIG")
    if not filename:
        raise ValueError("Camera source configuration unavailable")
    try:
        configuration = json.loads(Path(filename).read_text(encoding="utf-8"))
        source = configuration[f"{property_id}/{reference}"]
        parts = urlsplit(source)
        host = IPv4Address(parts.hostname or "")
        if (
            parts.scheme != "rtsp"
            or parts.port is None
            or parts.fragment
            or not any(host in network for network in PRIVATE_RANGES)
        ):
            raise ValueError
    except (OSError, TypeError, KeyError, ValueError) as exc:
        raise ValueError("No approved RTSP source is configured for this camera") from exc
    return source
