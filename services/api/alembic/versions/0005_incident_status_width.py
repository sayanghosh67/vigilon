"""Allow the notification-pending lifecycle state without truncation."""

import sqlalchemy as sa
from alembic import op

revision = "0005_incident_status_width"
down_revision = "0004_incident_workflow"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("incidents", "status", existing_type=sa.String(16), type_=sa.String(24))


def downgrade():
    raise RuntimeError("Narrowing incident status requires explicit review of existing incidents")
