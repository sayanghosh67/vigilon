
import httpx
from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from .cameras import property_scope
from .models import (
    Camera,
    DetectionEvent,
    Incident,
    IncidentCandidate,
    Notification,
    ReviewDecision,
)
from .monitor import inference_origin
from .security import DB, Auth, require

router = APIRouter(prefix="/workspace", tags=["workspace"])


def camera_query(principal):
    return select(Camera.id).where(
        Camera.property_id.in_(property_scope(principal)), Camera.retired_at.is_(None)
    )


@router.get("/summary")
def summary(principal: Auth, db: DB):
    require(db, principal, "camera.read")
    cameras = camera_query(principal)
    events = select(DetectionEvent.id).where(DetectionEvent.camera_id.in_(cameras))
    candidates = select(IncidentCandidate.id).where(
        IncidentCandidate.detection_event_id.in_(events)
    )
    return {
        "registered_cameras": db.scalar(select(func.count()).select_from(cameras.subquery())),
        "enabled_cameras": db.scalar(
            select(func.count())
            .select_from(Camera)
            .where(Camera.id.in_(cameras), Camera.active.is_(True))
        ),
        "pending_candidates": db.scalar(
            select(func.count())
            .select_from(IncidentCandidate)
            .where(
                IncidentCandidate.id.in_(candidates),
                ~select(ReviewDecision.id)
                .where(ReviewDecision.candidate_id == IncidentCandidate.id)
                .exists(),
            )
        ),
        "verified_incidents": db.scalar(
            select(func.count()).select_from(Incident).where(Incident.candidate_id.in_(candidates))
        ),
        "unread_notifications": db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == principal.user.id, Notification.read_at.is_(None))
        ),
    }


@router.get("/inference")
def inference_status(principal: Auth, db: DB):
    require(db, principal, "camera.read")
    try:
        response = httpx.get(f"{inference_origin()}/health/ready", timeout=4, trust_env=False)
        result = response.json()
        return {"status": result["status"], "models": result["models"]}
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Inference service is unreachable") from exc
