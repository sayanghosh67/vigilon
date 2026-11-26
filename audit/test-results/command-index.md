# Audit command results

| Command or check | Result |
|---|---|
| `pytest -q` with isolated PostgreSQL and Redis | Exit 0, 19 passed, no skips reported |
| `npm run test` | Exit 0, 3 passed |
| `npm run lint` and `npm run typecheck` | Exit 0 |
| `npm run build` | Exit 0 on baseline and after fixes |
| `ruff check services tests ml/datasets/scripts` | Exit 0 |
| `pip check` | Exit 0, dependency consistency only |
| `npm audit --json` | Exit 0, zero advisories reported |
| `alembic upgrade head` and `alembic current` | Exit 0, `0006_residence_requests` |
| `render blueprints validate render.yaml` scoped to existing workspace | Exit 0, valid |
| Chrome through Playwright | Auth, route and media results in this directory. Initial early-submit race and overlapping log capture were followed by clean scoped retests. |
| `python services/inference/scripts/benchmark.py --output <isolated-dir>` | Exit 0, all three models, 11 still images per device configuration and 24 sampled frames in the test video |
| `docker compose config` | Blocked, Docker CLI absent |
