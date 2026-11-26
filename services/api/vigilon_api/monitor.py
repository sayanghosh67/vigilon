"""Authenticated transport to the private inference service."""

import hashlib
import os
from asyncio import timeout
from secrets import token_urlsafe
from typing import Annotated, Literal
from urllib.parse import urlencode, urlsplit, urlunsplit
from uuid import UUID

import httpx
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from redis.exceptions import RedisError
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from .cameras import get_camera
from .db import DEFAULT_REDIS_URL, database_url, engine
from .evidence import MAX_EVIDENCE_BYTES
from .incidents import persist_observations
from .security import (
    DB,
    Auth,
    Principal,
    cookie_name,
    current_user,
    digest,
    redis_client,
    require,
    same_origin,
    session_principal,
)

router = APIRouter(prefix="/monitor", tags=["monitoring"])
MODES = {"image": 20 * 1024 * 1024, "video": 100 * 1024 * 1024}


def inference_origin():
    return os.getenv("INFERENCE_BASE_URL", "http://127.0.0.1:8010").rstrip("/")


def inference_headers():
    token = os.getenv("VIGILON_INFERENCE_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def ticket_store():
    return redis_client(os.getenv("REDIS_URL", DEFAULT_REDIS_URL))


@router.post("/ticket/{purpose}")
def issue_ticket(
    purpose: Literal["image", "video", "live", "webcam"],
    principal: Auth,
    db: DB,
):
    if purpose == "webcam":
        require_webcam_role(principal)
    else:
        require(db, principal, "camera.read")
        if principal.user.role not in {"admin", "manager", "operator"}:
            raise HTTPException(403, "Monitoring access denied")
    ticket = token_urlsafe(32)
    try:
        ticket_store().set(f"vigilon:monitor:{purpose}:{digest(ticket)}", principal.token, ex=60)
    except RedisError as exc:
        raise HTTPException(503, "Monitoring authorization unavailable") from exc
    return {"ticket": ticket}


def redeem_ticket(ticket, purpose):
    if len(ticket) != 43 or not ticket.isascii():
        raise HTTPException(401, "Invalid monitoring ticket")
    try:
        raw = ticket_store().getdel(f"vigilon:monitor:{purpose}:{digest(ticket)}")
    except RedisError as exc:
        raise HTTPException(503, "Monitoring authorization unavailable") from exc
    if raw is None:
        raise HTTPException(401, "Invalid or expired monitoring ticket")
    return raw.decode()


def media_principal(mode: str, request: Request, response: Response, db: DB):
    auth = request.headers.get("authorization")
    if auth is None:
        return current_user(request, response, db)
    same_origin(request)
    scheme, _, ticket = auth.partition(" ")
    if scheme.lower() != "bearer" or mode not in MODES:
        raise HTTPException(401, "Invalid monitoring authorization")
    return session_principal(redeem_ticket(ticket, mode), db)


def socket_credentials(socket, purpose):
    same_origin(socket)
    protocols = socket.scope.get("subprotocols", [])
    if protocols:
        if len(protocols) != 2 or protocols[0] != "vigilon-monitor":
            raise HTTPException(401, "Invalid monitoring authorization")
        return redeem_ticket(protocols[1], purpose), protocols[0]
    return socket.cookies.get(cookie_name(), ""), None


@router.post("/{mode}")
async def media(
    mode: str,
    request: Request,
    principal: Annotated[Principal, Depends(media_principal)],
    db: DB,
    camera_id: UUID | None = None,
    annotated: bool = False,
    retain_evidence: bool = False,
):
    require(db, principal, "camera.write" if principal.user.role == "manager" else "camera.read")
    if principal.user.role not in {"admin", "manager", "operator"} or mode not in MODES:
        raise HTTPException(403, "Monitoring access denied")

    if camera_id is not None and (mode != "video" or annotated):
        raise HTTPException(422, "Camera candidate generation requires video JSON analysis")
    if retain_evidence and camera_id is None:
        raise HTTPException(422, "Retained evidence requires a registered camera")
    source = bytearray() if retain_evidence else None
    camera = get_camera(db, principal, camera_id) if camera_id else None
    media_hash = hashlib.sha256()
    # Release the pooled connection during upload and inference.
    db.commit()

    async def body():
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if source is not None:
                if size > MAX_EVIDENCE_BYTES:
                    raise HTTPException(413, "Retained video must be at most 16 MiB")
                source.extend(chunk)
            if size > MODES[mode]:
                raise HTTPException(413, "Media upload too large")
            media_hash.update(chunk)
            yield chunk

    client = httpx.AsyncClient(timeout=httpx.Timeout(600, connect=5), trust_env=False)
    headers = inference_headers() | {"Content-Type": "application/octet-stream"}
    try:
        upstream = await client.send(
            client.build_request(
                "POST",
                f"{inference_origin()}/v1/{mode}",
                params=request.query_params,
                headers=headers,
                content=body(),
            ),
            stream=True,
        )
    except HTTPException:
        await client.aclose()
        raise
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(503, "Inference service unavailable") from exc

    async def cleanup():
        await upstream.aclose()
        await client.aclose()

    if camera is not None and upstream.status_code == 200:
        from fastapi.responses import JSONResponse

        try:
            await upstream.aread()
            payload = upstream.json()
            ready = await client.get(f"{inference_origin()}/health/ready")
            ready.raise_for_status()
            principal = session_principal(principal.token, db)
            get_camera(db, principal, camera.id)
            payload["candidate_ids"] = persist_observations(
                db,
                principal,
                camera,
                media_hash.hexdigest(),
                payload,
                ready.json()["models"],
                source,
            )
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise HTTPException(
                502, "Inference response did not provide review observations"
            ) from exc
        finally:
            await cleanup()
        return JSONResponse(payload, headers={"Cache-Control": "no-store"})

    result_headers = {"Cache-Control": "no-store"}
    for key in ("content-type", "content-disposition", "retry-after"):
        if key in upstream.headers:
            result_headers[key] = upstream.headers[key]
    return StreamingResponse(
        upstream.aiter_bytes(),
        status_code=upstream.status_code,
        headers=result_headers,
        background=BackgroundTask(cleanup),
    )


def require_webcam_role(principal):
    if principal.user.role not in {"resident", "admin", "manager", "operator"}:
        raise HTTPException(403, "Webcam access denied")


def authorize_socket(raw):
    with Session(engine(database_url())) as db:
        require_webcam_role(session_principal(raw, db))


@router.websocket("/live")
async def live(socket: WebSocket):
    try:
        raw, protocol = await run_in_threadpool(socket_credentials, socket, "webcam")
        await run_in_threadpool(authorize_socket, raw)
    except HTTPException:
        await socket.close(code=1008)
        return
    parsed = urlsplit(inference_origin())
    scheme = "wss" if parsed.scheme == "https" else "ws"
    query = urlencode({"options": socket.query_params.get("options", "{}")})
    remote = urlunsplit((scheme, parsed.netloc, parsed.path + "/v1/live", query, ""))
    await socket.accept(subprotocol=protocol)
    try:
        async with (
            timeout(900),
            connect(
                remote,
                additional_headers=inference_headers(),
                open_timeout=20,
                close_timeout=1,
                max_size=2 * 1024 * 1024,
                proxy=None,
            ) as upstream,
        ):
            while True:
                async with timeout(20):
                    frame = await socket.receive_bytes()
                await run_in_threadpool(authorize_socket, raw)
                if len(frame) > 2 * 1024 * 1024:
                    await socket.close(code=1009)
                    return
                await upstream.send(frame)
                result = await upstream.recv()
                await socket.send_text(result)
    except WebSocketDisconnect:
        pass
    except HTTPException:
        await socket.close(code=1008)
    except (WebSocketException, OSError, TimeoutError):
        await socket.close(code=1013)


def camera_snapshot(raw, camera_id):
    with Session(engine(database_url())) as db:
        user = session_principal(raw, db)
        if user.user.role not in {"admin", "manager", "operator"}:
            raise HTTPException(403, "Camera monitoring access denied")
        camera = get_camera(db, user, camera_id)
        if camera.stream_protocol != "rtsp" or not camera.active:
            raise HTTPException(409, "Camera must be enabled with a configured RTSP source")
        return str(camera.property_id), camera.stream_secret_ref


@router.websocket("/cameras/{camera_id}/live")
async def registered_live(socket: WebSocket, camera_id: UUID):
    try:
        raw, protocol = await run_in_threadpool(socket_credentials, socket, "live")
        property_id, reference = await run_in_threadpool(camera_snapshot, raw, camera_id)
    except HTTPException:
        await socket.close(code=1008)
        return
    parsed = urlsplit(inference_origin())
    remote = urlunsplit(
        (
            "wss" if parsed.scheme == "https" else "ws",
            parsed.netloc,
            parsed.path + "/v1/registered-camera",
            urlencode(
                {
                    "property_id": property_id,
                    "reference": reference,
                    "options": socket.query_params.get("options", "{}"),
                }
            ),
            "",
        )
    )
    await socket.accept(subprotocol=protocol)
    try:
        async with (
            timeout(900),
            connect(
                remote,
                additional_headers=inference_headers(),
                open_timeout=20,
                close_timeout=1,
                max_size=2 * 1024 * 1024,
                proxy=None,
            ) as upstream,
        ):
            async for message in upstream:
                current = await run_in_threadpool(camera_snapshot, raw, camera_id)
                if current != (property_id, reference):
                    await socket.close(code=1008)
                    return
                await socket.send_text(message)
    except (WebSocketDisconnect, RuntimeError):
        pass
    except (HTTPException, WebSocketException, OSError, TimeoutError):
        await socket.close(code=1013)
