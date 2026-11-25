from alembic import context
from vigilon_api.db import database_url, engine
from vigilon_api.models import Base

LEGACY_TABLES = {"projects", "model_versions", "inference_jobs"}


def include_name(name, type_, parent_names):
    # Ignore tables outside the application's managed metadata and the adopted baseline.
    return type_ != "table" or (name in Base.metadata.tables and name not in LEGACY_TABLES)


def include_object(object_, name, type_, reflected, compare_to):
    return type_ != "table" or name not in LEGACY_TABLES


def configure(**kwargs):
    context.configure(
        target_metadata=Base.metadata,
        include_name=include_name,
        include_object=include_object,
        **kwargs,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    configure(url=database_url(), literal_binds=True)
else:
    with engine(database_url()).connect() as connection:
        configure(connection=connection)
