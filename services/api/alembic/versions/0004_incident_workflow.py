"""Persist scoped observation context and review workflow state."""

import sqlalchemy as sa
from alembic import op

revision = "0004_incident_workflow"
down_revision = "0003_roles"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("detection_events", "confidence", nullable=True)
    op.alter_column("detection_events", "model_version_id", nullable=True)
    op.drop_constraint("ck_incident_status", "incidents", type_="check")
    op.create_check_constraint(
        "ck_incident_status",
        "incidents",
        "status IN ('open', 'closed', 'notification_pending', "
        "'notified', 'acknowledged', 'resolved')",
    )
    op.drop_constraint("ck_review_decision", "review_decisions", type_="check")
    op.create_check_constraint(
        "ck_review_decision",
        "review_decisions",
        "decision IN ('approve', 'reject', 'inconclusive')",
    )
    op.create_table(
        "candidate_context",
        sa.Column(
            "candidate_id", sa.Uuid(), sa.ForeignKey("incident_candidates.id"), primary_key=True
        ),
        sa.Column("property_id", sa.Uuid(), sa.ForeignKey("properties.id"), nullable=False),
        sa.Column("floor_id", sa.Uuid(), sa.ForeignKey("floors.id")),
        sa.Column("camera_code", sa.String(64), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column("location", sa.String(200), nullable=False),
        sa.Column("jurisdiction", sa.String(100), nullable=False),
        sa.Column("media_sha256", sa.String(64), nullable=False),
        sa.Column("frame_offset", sa.Float(), nullable=False),
        sa.Column("dedupe_key", sa.String(64), nullable=False, unique=True),
    )
    op.create_index("ix_candidate_context_property_id", "candidate_context", ["property_id"])


def downgrade():
    raise RuntimeError("Incident workflow downgrade requires explicit archival and migration")
