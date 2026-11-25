"""Install the built-in role and permission catalogue."""

from alembic import op
from sqlalchemy import String, column, table

revision = "0003_roles"
down_revision = "0002_backend"
branch_labels = None
depends_on = None

# Frozen migration data. Change the catalogue with a subsequent migration.
CATALOGUE = {
    "applicant": (),
    "resident": (),
    "manager": ("camera.read", "camera.write", "membership.review"),
    "authority": ("camera.read",),
    "operator": ("camera.read",),
    "admin": ("camera.read", "camera.write", "membership.review", "administration"),
}


def upgrade():
    op.bulk_insert(table("roles", column("name", String())), [{"name": name} for name in CATALOGUE])
    op.bulk_insert(
        table("permissions", column("name", String())),
        [
            {"name": name}
            for name in sorted(
                {permission for values in CATALOGUE.values() for permission in values}
            )
        ],
    )
    op.bulk_insert(
        table("role_permissions", column("role", String()), column("permission", String())),
        [
            {"role": role, "permission": permission}
            for role, permissions in CATALOGUE.items()
            for permission in permissions
        ],
    )


def downgrade():
    for name in ("role_permissions", "permissions", "roles"):
        op.execute(table(name).delete())
