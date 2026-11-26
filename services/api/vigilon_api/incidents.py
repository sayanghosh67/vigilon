from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from .cameras import property_scope
from .evidence import retain_source_clip, source_clip_response
from .models import (
    Apartment,
    AuthorityApplication,
    CandidateContext,
    CandidateEvidence,
    DetectionEvent,
    DispatchRecord,
    Incident,
    IncidentCandidate,
    ModelVersion,
    Notification,
    Property,
    PropertyGrant,
    PropertyMembership,
    ReviewDecision,
    User,
)
from .security import DB, Auth, audit, commit, digest, flush, require

router = APIRouter(tags=["incidents"])
TYPES = {
    "fire",
    "smoke",
    "road_accident_candidate",
    "motion_incident_candidate",
    "vehicle_stopping_candidate",
    "restricted_zone",
}
ROAD = {"road_accident_candidate", "motion_incident_candidate", "vehicle_stopping_candidate"}


def persist_observations(db, principal, camera, media_sha256, payload, catalogue, source=None):
    # Serialize retries of the same camera analysis, including retries across API processes.
    placement = (camera.property_id, camera.floor_id, camera.location, camera.retired_at)
    db.refresh(camera, with_for_update=True)
    if placement != (camera.property_id, camera.floor_id, camera.location, camera.retired_at):
        raise HTTPException(409, "Camera placement changed during analysis")
    property_ = db.get(Property, camera.property_id)
    known_models = {row["id"]: row for row in catalogue if row["available"]}
    added = []
    evidence_candidates = []
    for event in (event for frame in payload.get("frames", []) for event in frame["events"]):
        label = event["type"]
        if label not in TYPES:
            continue
        offset = event["timestamp_seconds"]
        detection = event.get("detection", {})
        info = known_models.get(detection.get("model"))
        track = detection.get("track_id")
        key = digest(f"{camera.id}:{media_sha256}:{label}:{offset}:{track}:{event.get('zone')}")
        existing = db.scalar(
            select(CandidateContext.candidate_id).where(CandidateContext.dedupe_key == key)
        )
        if existing is not None:
            evidence_candidates.append(existing)
            continue
        model_id = None
        if info:
            model_id = db.scalar(
                select(ModelVersion.id).where(
                    ModelVersion.model_key == info["id"],
                    ModelVersion.version == info["version"],
                )
            )
            if not model_id:
                from sqlalchemy.dialects.postgresql import insert

                db.execute(
                    insert(ModelVersion)
                    .values(
                        model_key=info["id"],
                        version=info["version"],
                        artifact_uri=info["url"],
                        artifact_sha256=info["sha256"],
                    )
                    .on_conflict_do_nothing(index_elements=["model_key", "version"])
                )
                model_id = db.scalar(
                    select(ModelVersion.id).where(
                        ModelVersion.model_key == info["id"],
                        ModelVersion.version == info["version"],
                    )
                )
        observation = DetectionEvent(
            id=uuid4(),
            camera_id=camera.id,
            model_version_id=model_id,
            label=label,
            confidence=detection.get("confidence") if info else None,
            detected_at=datetime.now(UTC),
        )
        db.add(observation)
        flush(db)
        candidate = IncidentCandidate(id=uuid4(), detection_event_id=observation.id)
        db.add(candidate)
        flush(db)
        db.add(
            CandidateContext(
                candidate_id=candidate.id,
                property_id=property_.id,
                floor_id=camera.floor_id,
                camera_code=camera.code,
                address=property_.address,
                location=camera.location,
                jurisdiction=property_.jurisdiction,
                media_sha256=media_sha256,
                frame_offset=offset,
                dedupe_key=key,
            )
        )
        audit(db, principal.user, "candidate.uploaded_video", candidate.id)
        added.append(str(candidate.id))
        evidence_candidates.append(candidate.id)
    if source is not None:
        retain_source_clip(db, evidence_candidates, media_sha256, source)
    commit(db)
    return added


class Decision(BaseModel):
    decision: Literal["approve", "reject", "inconclusive"]
    reason: str = Field(min_length=3, max_length=500, pattern=r"\S")


class Escalation(BaseModel):
    department: Literal[
        "fire brigade", "police", "traffic authority", "ambulance", "building management"
    ]
    reference: str = Field(min_length=3, max_length=100, pattern=r"\S")


def scoped_candidates(principal):
    return select(CandidateContext).where(
        CandidateContext.property_id.in_(property_scope(principal))
    )


@router.get("/incidents/candidates")
def candidates(principal: Auth, db: DB, limit: int = Query(50, ge=1, le=100)):
    require(db, principal, "camera.read")
    result = []
    query = (
        scoped_candidates(principal)
        .add_columns(CandidateEvidence.candidate_id)
        .outerjoin(
            CandidateEvidence, CandidateEvidence.candidate_id == CandidateContext.candidate_id
        )
        .join(IncidentCandidate, IncidentCandidate.id == CandidateContext.candidate_id)
        .join(DetectionEvent, DetectionEvent.id == IncidentCandidate.detection_event_id)
        .order_by(DetectionEvent.detected_at.desc(), CandidateContext.candidate_id)
        .limit(limit)
    )
    for context, evidence_id in db.execute(query):
        item = db.get(IncidentCandidate, context.candidate_id)
        event = db.get(DetectionEvent, item.detection_event_id)
        decision = db.scalar(
            select(ReviewDecision.decision)
            .where(ReviewDecision.candidate_id == item.id)
            .order_by(ReviewDecision.created_at.desc())
            .limit(1)
        )
        incident = db.scalar(select(Incident).where(Incident.candidate_id == item.id))
        result.append(
            {
                "id": item.id,
                "label": event.label,
                "confidence": event.confidence,
                "received_at": event.detected_at,
                "camera_code": context.camera_code,
                "floor_id": context.floor_id,
                "address": context.address,
                "location": context.location,
                "frame_offset": context.frame_offset,
                "has_evidence": evidence_id is not None,
                "decision": decision,
                "incident_id": incident.id if incident else None,
                "status": incident.status if incident else None,
            }
        )
    return result


@router.get("/incidents/candidates/{candidate_id}/evidence")
def candidate_evidence(candidate_id: UUID, principal: Auth, db: DB):
    require(db, principal, "camera.read")
    context = db.scalar(
        scoped_candidates(principal).where(CandidateContext.candidate_id == candidate_id)
    )
    if context is None:
        raise HTTPException(404, "Candidate not found")
    return source_clip_response(db, candidate_id)


def recipients(db, context, event):
    if event.label in ROAD:
        return set(
            db.scalars(
                select(AuthorityApplication.user_id)
                .join(User, User.id == AuthorityApplication.user_id)
                .where(
                    AuthorityApplication.status == "approved",
                    User.role == "authority",
                    User.active.is_(True),
                    AuthorityApplication.jurisdiction == context.jurisdiction,
                )
            )
        )
    members = (
        select(PropertyMembership.user_id)
        .join(User, User.id == PropertyMembership.user_id)
        .where(
            PropertyMembership.property_id == context.property_id,
            PropertyMembership.status == "approved",
            User.active.is_(True),
        )
    )
    if context.floor_id:
        members = members.where(
            PropertyMembership.apartment_id.in_(
                select(Apartment.id).where(Apartment.floor_id == context.floor_id)
            )
        )
    managers = (
        select(PropertyGrant.user_id)
        .join(User, User.id == PropertyGrant.user_id)
        .where(
            PropertyGrant.property_id == context.property_id,
            User.role == "manager",
            User.active.is_(True),
        )
    )
    return set(db.scalars(members)) | set(db.scalars(managers))


@router.post("/incidents/candidates/{candidate_id}/review")
def review(candidate_id: UUID, data: Decision, principal: Auth, db: DB):
    require(db, principal, "camera.read")
    if principal.user.role not in {"admin", "manager", "operator"}:
        raise HTTPException(403, "Review access denied")
    context = db.scalar(
        scoped_candidates(principal)
        .where(CandidateContext.candidate_id == candidate_id)
        .with_for_update()
    )
    if context is None:
        raise HTTPException(404, "Candidate not found")
    candidate = db.get(IncidentCandidate, candidate_id)
    decisions = select(ReviewDecision.id).where(
        ReviewDecision.candidate_id == candidate_id,
        ReviewDecision.decision.in_(["approve", "reject"]),
    )
    if db.scalar(decisions.limit(1)):
        raise HTTPException(409, "Candidate already has a final decision")
    db.add(
        ReviewDecision(
            candidate_id=candidate_id,
            reviewer_id=principal.user.id,
            decision=data.decision,
            reason=data.reason.strip(),
        )
    )
    audit(db, principal.user, f"candidate.{data.decision}", candidate_id)
    if data.decision != "approve":
        commit(db)
        return {"decision": data.decision}
    event = db.get(DetectionEvent, candidate.detection_event_id)
    eligible = recipients(db, context, event)
    incident = Incident(
        id=uuid4(),
        candidate_id=candidate_id,
        status="notified" if eligible else "notification_pending",
    )
    db.add(incident)
    flush(db)
    db.add_all(Notification(incident_id=incident.id, user_id=user_id) for user_id in eligible)
    commit(db)
    return {
        "incident_id": incident.id,
        "status": incident.status,
        "in_app_recipients": len(eligible),
    }


@router.get("/notifications")
def notifications(principal: Auth, db: DB):
    result = []
    for row in db.scalars(
        select(Notification)
        .where(Notification.user_id == principal.user.id)
        .order_by(Notification.created_at.desc())
        .limit(100)
    ):
        incident = db.get(Incident, row.incident_id)
        context = db.get(CandidateContext, incident.candidate_id)
        event = db.get(
            DetectionEvent, db.get(IncidentCandidate, incident.candidate_id).detection_event_id
        )
        result.append(
            {
                "id": row.id,
                "type": event.label,
                "address": context.address if context else None,
                "location": context.location if context else None,
                "read_at": row.read_at,
                "created_at": row.created_at,
            }
        )
    return result


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: UUID, principal: Auth, db: DB):
    row = db.scalar(
        select(Notification)
        .where(Notification.id == notification_id, Notification.user_id == principal.user.id)
        .with_for_update()
    )
    if row is None:
        raise HTTPException(404, "Notification not found")
    row.read_at = row.read_at or datetime.now(UTC)
    commit(db)
    return {"read_at": row.read_at}


@router.post("/incidents/{incident_id}/manual-escalations")
def escalate(incident_id: UUID, data: Escalation, principal: Auth, db: DB):
    require(db, principal, "camera.read")
    if principal.user.role not in {"admin", "manager", "authority"}:
        raise HTTPException(403, "Escalation access denied")
    incident = db.get(Incident, incident_id)
    if incident is None or not db.scalar(
        scoped_candidates(principal).where(CandidateContext.candidate_id == incident.candidate_id)
    ):
        raise HTTPException(404, "Incident not found")
    record = DispatchRecord(
        id=uuid4(),
        incident_id=incident.id,
        dispatcher_id=principal.user.id,
        department=data.department,
        reference=data.reference.strip(),
    )
    db.add(record)
    audit(db, principal.user, "incident.manual_escalation_logged", incident.id)
    commit(db)
    return {"id": record.id, "status": "manual_record_only"}


@router.post("/notifications/{notification_id}/acknowledge")
def acknowledge(notification_id: UUID, principal: Auth, db: DB):
    row = db.scalar(
        select(Notification)
        .where(Notification.id == notification_id, Notification.user_id == principal.user.id)
        .with_for_update()
    )
    if row is None:
        raise HTTPException(404, "Notification not found")
    incident = db.get(Incident, row.incident_id, with_for_update=True)
    row.read_at = row.read_at or datetime.now(UTC)
    if incident.status == "notified":
        incident.status = "acknowledged"
        audit(db, principal.user, "incident.acknowledged", incident.id)
    commit(db)
    return {"status": incident.status}


@router.post("/incidents/{incident_id}/resolve")
def resolve(incident_id: UUID, principal: Auth, db: DB):
    require(db, principal, "camera.read")
    if principal.user.role not in {"admin", "manager", "operator"}:
        raise HTTPException(403, "Resolution access denied")
    incident = db.get(Incident, incident_id, with_for_update=True)
    if incident is None or not db.scalar(
        scoped_candidates(principal).where(CandidateContext.candidate_id == incident.candidate_id)
    ):
        raise HTTPException(404, "Incident not found")
    if incident.status != "resolved":
        incident.status = "resolved"
        audit(db, principal.user, "incident.resolved", incident.id)
    commit(db)
    return {"status": incident.status}
