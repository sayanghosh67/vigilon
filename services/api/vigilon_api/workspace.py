import httpx
from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from .cameras import property_scope
from .models import (
    AuditLog,
    Building,
    Camera,
    CandidateContext,
    DetectionEvent,
    Floor,
    Incident,
    IncidentCandidate,
    Notification,
    Property,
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


@router.get("/twin")
def twin(principal: Auth, db: DB):
    require(db, principal, "camera.read")
    result = []
    properties = db.scalars(
        select(Property)
        .where(Property.id.in_(property_scope(principal)))
        .order_by(Property.identifier)
        .limit(100)
    )
    for property_ in properties:
        floors = db.execute(
            select(Floor, Building.name)
            .join(Building, Floor.building_id == Building.id)
            .where(Floor.property_id == property_.id)
            .order_by(Building.name, Floor.label, Floor.id)
        ).all()
        cameras = db.scalars(
            select(Camera)
            .where(Camera.property_id == property_.id, Camera.retired_at.is_(None))
            .order_by(Camera.code)
        ).all()
        incidents = db.execute(
            select(Incident.id, Incident.status, CandidateContext.floor_id, DetectionEvent.label)
            .join(CandidateContext, CandidateContext.candidate_id == Incident.candidate_id)
            .join(IncidentCandidate, IncidentCandidate.id == Incident.candidate_id)
            .join(DetectionEvent, DetectionEvent.id == IncidentCandidate.detection_event_id)
            .where(
                CandidateContext.property_id == property_.id,
                Incident.status.notin_(["resolved", "closed"]),
            )
            .order_by(Incident.created_at.desc())
            .limit(50)
        ).all()
        result.append(
            {
                "id": property_.id,
                "identifier": property_.identifier,
                "kind": property_.kind,
                "floors": [
                    {"id": floor.id, "label": floor.label, "building": building}
                    for floor, building in floors
                ],
                "cameras": [
                    {"id": cam.id, "floor_id": cam.floor_id, "code": cam.code, "active": cam.active}
                    for cam in cameras
                ],
                "incidents": [
                    {
                        "id": row.id,
                        "floor_id": row.floor_id,
                        "label": row.label,
                        "status": row.status,
                    }
                    for row in incidents
                ],
            }
        )
    return result


@router.get("/audit")
def audit_history(principal: Auth, db: DB):
    require(db, principal, "administration")
    return [
        {
            "id": row.id,
            "actor_id": row.actor_id,
            "action": row.action,
            "target_id": row.target_id,
            "created_at": row.created_at,
        }
        for row in db.scalars(
            select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id).limit(100)
        )
    ]


@router.get("/analytics")
def analytics(principal: Auth, db: DB):
    require(db, principal, "camera.read")
    day = func.date_trunc("day", func.timezone("UTC", DetectionEvent.detected_at))
    rows = db.execute(
        select(day, DetectionEvent.label, func.count())
        .join(IncidentCandidate, IncidentCandidate.detection_event_id == DetectionEvent.id)
        .join(CandidateContext, CandidateContext.candidate_id == IncidentCandidate.id)
        .where(CandidateContext.property_id.in_(property_scope(principal)))
        .group_by(day, DetectionEvent.label)
        .order_by(day.desc(), DetectionEvent.label)
        .limit(100)
    )
    return [
        {"date": date.date(), "category": label, "candidates": count} for date, label, count in rows
    ]
