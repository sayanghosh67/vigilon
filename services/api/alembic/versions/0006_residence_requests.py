"""Store unmatched residence applications until property inventory is available."""

import sqlalchemy as sa
from alembic import op

revision = "0006_residence_requests"
down_revision = "0005_incident_status_width"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("residence_request", sa.JSON(), nullable=True))


def downgrade():
    raise RuntimeError("Removing pending residence requests requires explicit data review")
