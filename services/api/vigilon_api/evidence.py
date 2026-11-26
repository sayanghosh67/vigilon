"""Private, bounded evidence storage for uploaded incident source clips."""

from hashlib import sha256

from fastapi import HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from .models import CandidateEvidence, EvidenceBlob

MAX_EVIDENCE_BYTES = 16 * 1024 * 1024
TOTAL_EVIDENCE_BYTES = 128 * 1024 * 1024

# The database serializes quota checks and writes, even across API processes.
EVIDENCE_QUOTA_LOCK = 0x5649474501


def retain_source_clip(db, candidate_ids, checksum, content):
    if not candidate_ids:
        return
    if not 0 < len(content) <= MAX_EVIDENCE_BYTES or sha256(content).hexdigest() != checksum:
        raise HTTPException(422, "Invalid evidence payload")
    db.execute(select(func.pg_advisory_xact_lock(EVIDENCE_QUOTA_LOCK)))
    exists = db.scalar(select(EvidenceBlob.sha256).where(EvidenceBlob.sha256 == checksum))
    if exists is None:
        used = db.scalar(select(func.coalesce(func.sum(EvidenceBlob.size_bytes), 0)))
        if used + len(content) > TOTAL_EVIDENCE_BYTES:
            raise HTTPException(507, "Private evidence storage is full")
        db.add(EvidenceBlob(sha256=checksum, payload=bytes(content), size_bytes=len(content)))
        db.flush()
    db.execute(
        insert(CandidateEvidence)
        .values(
            [{"candidate_id": candidate_id, "sha256": checksum} for candidate_id in candidate_ids]
        )
        .on_conflict_do_nothing(index_elements=["candidate_id"])
    )


def source_clip_response(db, candidate_id):
    row = db.execute(
        select(EvidenceBlob.payload, EvidenceBlob.sha256)
        .join(CandidateEvidence, CandidateEvidence.sha256 == EvidenceBlob.sha256)
        .where(CandidateEvidence.candidate_id == candidate_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "No retained source clip")
    clip, checksum = row
    if sha256(clip).hexdigest() != checksum:
        raise HTTPException(500, "Retained evidence failed its integrity check")
    suffix = ".video"
    if clip[4:8] == b"ftyp":
        suffix = ".mp4"
    elif clip[:4] == b"RIFF" and clip[8:12] == b"AVI ":
        suffix = ".avi"
    elif clip[:4] == b"\x1a\x45\xdf\xa3":
        suffix = ".webm"
    return Response(
        clip,
        media_type="application/octet-stream",
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="candidate-{candidate_id}{suffix}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
