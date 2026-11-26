"""Expire private evidence under an explicitly configured retention policy."""

import argparse
import logging
import os
from datetime import UTC, datetime, timedelta
from time import sleep

from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .db import database_url, engine
from .evidence import EVIDENCE_QUOTA_LOCK
from .models import CandidateEvidence, EvidenceBlob
from .security import audit

LOG = logging.getLogger(__name__)


def expire_evidence(db, cutoff, batch_size=100):
    """Delete expired links, audit each removal and collect unreferenced blobs atomically."""
    db.execute(select(func.pg_advisory_xact_lock(EVIDENCE_QUOTA_LOCK)))
    expired_ids = (
        select(CandidateEvidence.candidate_id)
        .where(CandidateEvidence.created_at <= cutoff)
        .order_by(CandidateEvidence.created_at, CandidateEvidence.candidate_id)
        .limit(batch_size)
    )
    removed = db.execute(
        delete(CandidateEvidence)
        .where(CandidateEvidence.candidate_id.in_(expired_ids))
        .returning(CandidateEvidence.candidate_id, CandidateEvidence.sha256)
    ).all()
    if not removed:
        return 0
    db.execute(
        delete(EvidenceBlob)
        .where(EvidenceBlob.sha256.in_({checksum for _, checksum in removed}))
        .where(
            ~select(CandidateEvidence.candidate_id)
            .where(CandidateEvidence.sha256 == EvidenceBlob.sha256)
            .exists()
        )
    )
    for candidate_id, _ in removed:
        audit(db, None, "evidence.expired", candidate_id)
    return len(removed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Run one maintenance cycle and exit.")
    args = parser.parse_args()
    try:
        days = int(os.environ["VIGILON_EVIDENCE_RETENTION_DAYS"])
        if not 1 <= days <= 3650:
            raise ValueError
    except (KeyError, ValueError):
        parser.error("VIGILON_EVIDENCE_RETENTION_DAYS must be explicitly set to 1–3650")
    logging.basicConfig(level=logging.INFO)

    while True:
        try:
            with Session(engine(database_url())) as db, db.begin():
                cutoff = datetime.now(UTC) - timedelta(days=days)
                count = expire_evidence(db, cutoff)
            LOG.info("Expired %d candidate evidence references", count)
        except SQLAlchemyError:
            LOG.error("Evidence maintenance failed")
            if args.once:
                return 1
        if args.once:
            return 0
        sleep(60)


if __name__ == "__main__":
    raise SystemExit(main())
