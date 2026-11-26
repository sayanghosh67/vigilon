# Deployment verification

- Vercel public home and auth pages loaded over HTTPS. Anonymous Command Centre navigation redirected to sign-in.
- Render FastAPI readiness returned 200 with PostgreSQL and Redis both healthy. Local Alembic head was `0006_residence_requests`; hosted database revision was not queried in this run.
- Render inference readiness initially exceeded a 35-second probe. It later returned HTTP 200. A single authenticated service-direct Firewatch/COCO request at 320px returned 200 in 43.565 seconds. The input was a test JPEG previously annotated by the local benchmark, so this establishes execution only.
- Earlier Render provider events confirmed `oomKilled` at the 512 MiB limit. This audit does not establish stable inference at normal resolution, concurrency, or sustained webcam/video traffic. Capacity must be measured on the target instance with unannotated test inputs and repeated representative loads.
- No production application test user was created. Browser-authenticated hosted uploads, operational roles, notification delivery and WebSocket streaming are unverified.
- Render Blueprint validation passed. Docker CLI was unavailable here. Persistent evidence and a queue worker were not provisioned.
- Production frontend: https://vigilon-henna.vercel.app

Frontend fixes are in commit `1d41fba`. They do not change backend or inference service code.

Vercel production alias verified after deployment. Server-rendered login and signup forms returned 200 with the new POST and hydration guards.
