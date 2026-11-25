# PostgreSQL

Compose starts PostgreSQL and runs the API's [Alembic migrations](../../services/api/alembic/) before starting the API. The [Phase 0 SQL baseline](../../services/api/alembic/versions/phase0_baseline.sql) remains part of that migration chain.
