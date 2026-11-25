#!/bin/sh
set -eu
if [ "${VIGILON_MIGRATE_ON_START:-0}" = "1" ]; then
    alembic upgrade head
fi
exec python -m uvicorn vigilon_api.main:app --host 0.0.0.0 --port "${PORT:-8000}" --ws-max-size 2097152 --no-proxy-headers
