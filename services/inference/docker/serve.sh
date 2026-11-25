#!/bin/sh
set -eu
exec python -m uvicorn vigilon_inference.api:app --host 0.0.0.0 --port "${PORT:-8010}" --ws-max-size 2097152 --no-proxy-headers
