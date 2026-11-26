import base64
import hmac
import os
import tempfile
from asyncio import sleep, timeout
from contextlib import asynccontextmanager
from io import BytesIO
from ipaddress import ip_address
from pathlib import Path
from threading import BoundedSemaphore
from time import monotonic

import cv2
from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError
from starlette.background import BackgroundTask

from .camera_stream import camera_target
from .engine import Engine
from .media import inspect_image, inspect_video, load_image, video_suffix
from .stream import Options, Stream, annotate

CAPACITY = BoundedSemaphore(1)
CAMERA_CAPACITY = BoundedSemaphore(2)


@asynccontextmanager
async def lifespan(app):
    low_memory = os.getenv("VIGILON_LOW_MEMORY") == "1"
    if low_memory:
        import torch

        torch.set_num_threads(1)
        torch.backends.mkldnn.enabled = False
        cv2.setNumThreads(1)
    app.state.engine = Engine(
        os.getenv("VIGILON_DEVICE", "auto"),
        accident=os.getenv("VIGILON_ACCIDENT", "1") != "0",
        defer_road=low_memory and os.getenv("VIGILON_EAGER_ROAD") != "1",
    )
    yield


app = FastAPI(title="VIGILON Inference", version="1.0.0", lifespan=lifespan)


def require_token(request):
    token = os.getenv("VIGILON_INFERENCE_TOKEN", "")
    supplied = request.headers.get("authorization", "")
    if token:
        allowed = hmac.compare_digest(supplied.encode(), f"Bearer {token}".encode())
    else:
        host = request.client.host if request.client else ""
        try:
            allowed = ip_address(host).is_loopback
        except ValueError:
            allowed = False
    if not allowed:
        raise HTTPException(
            401, "Inference bearer token required", headers={"WWW-Authenticate": "Bearer"}
        )


def options_from(raw):
    try:
        if len(raw) > 16000:
            raise ValueError
        return Options.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, "Invalid inference options") from exc


@asynccontextmanager
async def reserve(request):
    require_token(request)
    engine = request.app.state.engine
    if not engine.ready:
        raise HTTPException(503, "Required inference models are unavailable")
    if not CAPACITY.acquire(blocking=False):
        raise HTTPException(429, "Inference service is busy", headers={"Retry-After": "1"})
    try:
        yield engine
    finally:
        CAPACITY.release()


async def write_upload(request, dest, limit):
    header = request.headers.get("content-length")
    if header is not None:
        try:
            declared = int(header)
        except ValueError as exc:
            raise HTTPException(400, "Invalid Content-Length") from exc
        if declared < 0 or declared > limit:
            raise HTTPException(413, "Media upload too large")
    size = 0
    try:
        async with timeout(30):
            with dest.open("wb") as output:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > limit:
                        raise HTTPException(413, "Media upload too large")
                    output.write(chunk)
    except TimeoutError as exc:
        raise HTTPException(408, "Media upload timed out") from exc
    if not size:
        raise HTTPException(400, "Missing media body")


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready(request: Request):
    engine = request.app.state.engine
    return JSONResponse(
        {"status": "ready" if engine.ready else "unavailable", "models": engine.catalogue()},
        status_code=200 if engine.ready else 503,
    )


@app.get("/v1/models")
def registry(request: Request):
    require_token(request)
    return {"models": request.app.state.engine.catalogue()}


@app.post(
    "/v1/image",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        }
    },
)
async def image(request: Request, options: str = "{}", annotated: bool = False):
    async with reserve(request) as engine:
        config = options_from(options)
        with tempfile.TemporaryDirectory(prefix="vigilon-image-") as folder:
            media = Path(folder) / "image"
            await write_upload(request, media, 20 * 1024 * 1024)
            try:
                frame, payload = await run_in_threadpool(inspect_image, engine, media, config)
            except ValueError as exc:
                raise HTTPException(415, str(exc)) from exc
            if annotated:
                marked = annotate(frame, payload, config.zones)
                ok, data = cv2.imencode(".jpg", marked)
                if not ok:
                    raise HTTPException(500, "Cannot encode image")
                payload["annotated_jpeg_base64"] = base64.b64encode(data).decode("ascii")
        return JSONResponse(payload, headers={"Cache-Control": "no-store"})


@app.post(
    "/v1/video",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        }
    },
)
async def video(
    request: Request,
    options: str = "{}",
    annotated: bool = False,
    seconds: int = Query(30, ge=1, le=60),
):
    async with reserve(request) as engine:
        config = options_from(options)
        if config.fps * seconds > 900:
            raise HTTPException(
                422, "Reduce analysis FPS or duration to at most 900 sampled frames"
            )
        directory = tempfile.TemporaryDirectory(prefix="vigilon-video-")
        folder = Path(directory.name)
        keep = False
        try:
            raw = folder / "upload"
            await write_upload(request, raw, 100 * 1024 * 1024)
            with raw.open("rb") as source:
                try:
                    suffix = video_suffix(source.read(16))
                except ValueError as exc:
                    raise HTTPException(415, str(exc)) from exc
            media = raw.rename(raw.with_suffix(suffix))
            output = folder / "annotated.mp4" if annotated else None
            try:
                payload = await run_in_threadpool(
                    inspect_video,
                    engine,
                    media,
                    config,
                    seconds,
                    output,
                    collect_frames=not annotated,
                )
            except ValueError as exc:
                raise HTTPException(415, str(exc)) from exc
            if output is not None:
                response = FileResponse(
                    output,
                    media_type="video/mp4",
                    filename="annotated.mp4",
                    background=BackgroundTask(directory.cleanup),
                    headers={"Cache-Control": "no-store"},
                )
                keep = True
                return response
            return JSONResponse(payload, headers={"Cache-Control": "no-store"})
        finally:
            if not keep:
                directory.cleanup()


@app.websocket("/v1/live")
async def live_frames(socket: WebSocket):
    try:
        require_token(socket)
        config = options_from(socket.query_params.get("options", "{}"))
    except HTTPException:
        await socket.close(code=1008)
        return
    engine = socket.app.state.engine
    if not engine.ready or not CAPACITY.acquire(blocking=False):
        await socket.close(code=1013)
        return
    try:
        await socket.accept()
        stream = Stream(engine, config)
        started = monotonic()
        last = float("-inf")
        async with timeout(900):
            while True:
                async with timeout(20):
                    content = await socket.receive_bytes()
                now = monotonic()
                if len(content) > 2 * 1024 * 1024:
                    await socket.close(code=1009)
                    return
                if now - last < 0.9 / config.fps:
                    await socket.send_json({"status": "rate_limited"})
                    continue
                last = now
                frame = await run_in_threadpool(load_image, BytesIO(content))
                row = await run_in_threadpool(stream.process, frame, now - started)
                await socket.send_json(row)
    except (WebSocketDisconnect, TimeoutError):
        pass
    except ValueError:
        await socket.close(code=1003)
    finally:
        CAPACITY.release()


@app.websocket("/v1/registered-camera")
async def registered_camera(socket: WebSocket):
    try:
        require_token(socket)
        config = options_from(socket.query_params.get("options", "{}"))
    except HTTPException:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        url = camera_target(socket.query_params["property_id"], socket.query_params["reference"])
    except (KeyError, ValueError):
        await socket.send_json({"status": "unconfigured"})
        await socket.close(code=1008)
        return
    engine = socket.app.state.engine
    if not engine.ready or not CAMERA_CAPACITY.acquire(blocking=False):
        await socket.send_json({"status": "unavailable"})
        await socket.close(code=1013)
        return
    delay = 1.0
    try:
        async with timeout(900):
            while True:
                capture = await run_in_threadpool(
                    cv2.VideoCapture,
                    url,
                    cv2.CAP_FFMPEG,
                    [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000],
                )
                try:
                    if capture.isOpened():
                        stream = Stream(engine, config)
                        started = monotonic()
                        last = float("-inf")
                        while True:
                            ok, frame = await run_in_threadpool(capture.read)
                            if not ok or frame.shape[0] * frame.shape[1] > 8_300_000:
                                break
                            now = monotonic()
                            if now - last < 1 / config.fps:
                                continue
                            last = now
                            delay = 1.0
                            payload = await run_in_threadpool(stream.process, frame, now - started)
                            rendered = await run_in_threadpool(
                                annotate, frame, payload, config.zones
                            )
                            if rendered.shape[1] > 800:
                                rendered = cv2.resize(
                                    rendered,
                                    (800, round(rendered.shape[0] * 800 / rendered.shape[1])),
                                )
                            ok, encoded = cv2.imencode(
                                ".jpg", rendered, [cv2.IMWRITE_JPEG_QUALITY, 67]
                            )
                            if ok:
                                payload["jpeg"] = base64.b64encode(encoded).decode("ascii")
                            await socket.send_json({"status": "monitoring", **payload})
                    await socket.send_json({"status": "reconnecting"})
                finally:
                    await run_in_threadpool(capture.release)
                await sleep(delay)
                delay = min(delay * 2, 10)
    except (WebSocketDisconnect, TimeoutError):
        pass
    finally:
        CAMERA_CAPACITY.release()
