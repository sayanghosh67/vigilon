from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from test_phase2 import Browser, accepted, camera_payload, create_property, register_house
from test_phase2 import admin as admin
from test_phase2 import integration_database as integration_database
from vigilon_api.db import database_url, engine
from vigilon_api.evidence_worker import expire_evidence
from vigilon_api.incidents import persist_observations
from vigilon_api.models import AuditLog, Camera, CandidateEvidence, EvidenceBlob, IncidentCandidate
from vigilon_api.security import session_principal


def test_retained_clip_requires_camera_scope_and_is_deduplicated(admin):
    house_id, _ = create_property(admin)
    house_camera = accepted(admin.request("POST", "/cameras", json=camera_payload(house_id)))
    manager, manager_id, other_house, _ = register_house(admin)
    accepted(
        admin.request(
            "PUT", f"/properties/{other_house}/grants/{manager_id}", json={"role": "manager"}
        ),
        200,
    )
    # Transactional storage fixture. Actual video inference is exercised separately.
    clip = b"\x00\x00\x00\x18ftypmp42fixture"
    checksum = sha256(clip).hexdigest()
    analysis = {
        "frames": [
            {"events": [{"type": "smoke", "timestamp_seconds": offset}]} for offset in (2, 5)
        ]
    }
    token = admin.cookies.get("__Host-vigilon_session")
    with Session(engine(database_url()), expire_on_commit=False) as db:
        principal = session_principal(token, db)
        camera = db.scalar(select(Camera).where(Camera.code == house_camera["code"]))
        candidate_ids = persist_observations(db, principal, camera, checksum, analysis, [])
        assert len(candidate_ids) == 2
        assert persist_observations(db, principal, camera, checksum, analysis, [], clip) == []
        assert db.scalar(select(func.count()).select_from(EvidenceBlob)) == 1

    listed = accepted(admin.request("GET", "/incidents/candidates"), 200)
    assert {row["id"] for row in listed if row["has_evidence"]} == set(candidate_ids)
    for candidate_id in candidate_ids:
        url = f"/incidents/candidates/{candidate_id}/evidence"
        assert Browser().request("GET", url).status_code == 401
        assert manager.request("GET", url).status_code == 404
        retained = admin.request("GET", url)
        assert retained.status_code == 200
        assert retained.content == clip
        assert retained.headers["Cache-Control"] == "private, no-store"
        assert retained.headers["X-Content-Type-Options"] == "nosniff"
        assert retained.headers["Content-Disposition"].startswith("attachment;")

    old, current = map(UUID, candidate_ids)
    now = datetime.now(UTC)
    with Session(engine(database_url())) as db, db.begin():
        db.execute(
            update(CandidateEvidence)
            .where(CandidateEvidence.candidate_id == old)
            .values(created_at=now - timedelta(days=31))
        )
        assert expire_evidence(db, now - timedelta(days=30)) == 1
        assert db.scalar(select(func.count()).select_from(EvidenceBlob)) == 1
        assert db.get(IncidentCandidate, old) is not None
    assert admin.request("GET", f"/incidents/candidates/{old}/evidence").status_code == 404
    assert admin.request("GET", f"/incidents/candidates/{current}/evidence").content == clip

    with Session(engine(database_url())) as db, db.begin():
        assert expire_evidence(db, now + timedelta(days=1)) == 1
        assert expire_evidence(db, now + timedelta(days=1)) == 0
        assert db.scalar(select(func.count()).select_from(EvidenceBlob)) == 0
        entries = db.scalars(select(AuditLog).where(AuditLog.action == "evidence.expired")).all()
        assert {entry.target_id for entry in entries} == {old, current}
        assert all(entry.actor_id is None for entry in entries)
