"""Index the age of retained candidate sources for opt-in expiration."""

import sqlalchemy as sa
from alembic import op

revision = "0008_evidence_retention"
down_revision = "0007_candidate_evidence"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "candidate_evidence",
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_candidate_evidence_created_at", "candidate_evidence", ["created_at", "candidate_id"]
    )


def downgrade():
    op.drop_index("ix_candidate_evidence_created_at", table_name="candidate_evidence")
    op.drop_column("candidate_evidence", "created_at")
