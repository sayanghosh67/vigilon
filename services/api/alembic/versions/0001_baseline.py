"""Adopt or create the Phase 0 PostgreSQL schema."""

from pathlib import Path

from alembic import context, op
from sqlalchemy import inspect

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None

TABLES = {"projects", "model_versions", "inference_jobs"}


def upgrade():
    existing = (
        set()
        if context.is_offline_mode()
        else TABLES.intersection(inspect(op.get_bind()).get_table_names())
    )
    if existing == TABLES:
        return
    if existing:
        raise RuntimeError("Incomplete Phase 0 database schema")
    sql = Path(__file__).with_name("phase0_baseline.sql").read_text(encoding="utf-8")
    statements = sql.removeprefix("BEGIN;").strip().removesuffix("COMMIT;")
    for statement in statements.split(";"):
        if statement.strip():
            op.execute(statement.strip())


def downgrade():
    for table in ("inference_jobs", "model_versions", "projects"):
        op.drop_table(table)
