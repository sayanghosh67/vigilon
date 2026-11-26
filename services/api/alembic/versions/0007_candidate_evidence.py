"""Store bounded private source clips for incident candidates."""

import sqlalchemy as sa
from alembic import op

revision = "0007_candidate_evidence"
down_revision = "0006_residence_requests"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "evidence_blobs",
        sa.Column("sha256", sa.String(64), primary_key=True),
        sa.Column("payload", sa.LargeBinary(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.CheckConstraint("sha256 ~ '^[a-f0-9]{64}$'", name="ck_evidence_blobs_sha"),
        sa.CheckConstraint(
            "size_bytes BETWEEN 1 AND 16777216 AND size_bytes = octet_length(payload)",
            name="ck_evidence_blobs_size",
        ),
    )
    op.create_table(
        "candidate_evidence",
        sa.Column(
            "candidate_id",
            sa.Uuid(),
            sa.ForeignKey("incident_candidates.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "sha256",
            sa.String(64),
            sa.ForeignKey("evidence_blobs.sha256"),
            nullable=False,
        ),
    )
    op.create_index("ix_candidate_evidence_sha256", "candidate_evidence", ["sha256"])


def downgrade():
    raise RuntimeError("Removing retained evidence requires explicit data review")
