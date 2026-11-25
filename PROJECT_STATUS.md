# Project status

## Phase 0

Complete as of 25 November 2026.

- Git repository, npm workspace, Next.js frontend, and FastAPI backend initialized.
- PostgreSQL and Redis configured with persistent Compose volumes and health checks.
- Frontend fetches live API readiness. API exposes liveness, readiness, and OpenAPI.
- Initial PostgreSQL schema, dependency locks, linting, formatting, and tests in place.
- [System architecture](docs/architecture.md), [database entities](docs/database.md), [API contracts](docs/api.md), and [Windows and macOS setup](docs/setup.md) documented.
- Inference and worker directories reserved. The model registry contains zero entries.

## Verification

- macOS full-stack smoke test used Node.js 24, Python 3.11, PostgreSQL 17.12, and Redis 8.12.0.
- PostgreSQL applied the initial schema. Redis responded to `PING`, API readiness returned HTTP 200, and the homepage showed **API status: Ready**.
- With Redis stopped, readiness returned HTTP 503, liveness returned HTTP 200, and the homepage showed **Dependencies unavailable**.
- The production web build, type check, linters, format checks, and eight tests passed.
- Compose configuration parsed successfully. Container builds and startup were unverified because Docker Engine was unavailable. Windows setup was documented and untested.

Model training, inference execution, queue processing, and product UI are outside Phase 0.

## Phase 2

Complete as of 25 November 2026.

- Alembic creates fresh schemas and upgrades existing Phase 0 databases. SQLAlchemy maps the Phase 2 entities.
- Resident and authority applications, verified property membership, explicit manager and operator grants, and jurisdiction-scoped authority access are implemented.
- Registration, sign-in, account status, and sign-out use the live API. Authentication uses Argon2id, expiring server-side sessions, CSRF protection, and Redis throttles.
- Camera CRUD supports property-scoped stream authorization, installation history, audit records, pagination, filters, and search.
- Incident, detection, evidence, notification, review, dispatch, and model records have schema definitions. Live stream ingestion and incident processing are deferred.
- Verified fresh PostgreSQL migrations, an upgrade preserving Phase 0 data, the PostgreSQL/Redis integration suite, and all three registration flows in headless Chrome. Compose configuration validates. Docker runtime and Windows were untested.

## Phase 3

Dataset preparation and audit tooling are in place. Optional custom training remains blocked by insufficient grouped flame and accident positives and the absence of cleared temporal footage. The local audit retained 12,197 fire/smoke and six accident images. The DoTA bundle contains annotation metadata. See the [dataset report](ml/datasets/DATASET_REPORT.md) for measured splits and source limitations.

## Phase 4 · Pretrained inference

- Firewatch YOLO11s, official Ultralytics YOLO11n COCO, and Road Anomaly YOLOv8s weights were downloaded, checksum-verified, and loaded locally.
- The inference service provides image and video API routes, a local webcam CLI, per-stream ByteTrack, restricted zones, persistence, and review candidates. Road inference is opt-in. Its observed false candidates require human review.
- Ran real image and recorded-video inference on Apple Silicon using MPS and CPU. See [verification](services/inference/VERIFICATION.md) for measured latency and observed misses and false positives.
- Custom model training is optional future research. The notebooks and dataset validators are preserved. No custom VIGILON checkpoint was trained.

## Phase 5 · Unified inference and vehicle movement

- Preserved all three verified third-party models and camera-local ByteTrack. Added opt-in stopping candidates for vehicles observed moving before a sustained stop. Observations use normalized frame displacement and require review.
- Verified real fire image inference and real recorded video with annotated MP4 output. Exercised the stopping rule with deterministic movement, a stationary baseline, and no claim of calibrated speed.

## Phase 6 · Monitoring transport

- Authenticated binary WebSocket feeds the private inference service. The browser Live Monitor requests webcam permission and overlays returned detections. The upload page streams authenticated image and video uploads and returns annotated JPEG or H.264 MP4.
- Verified a real JPEG over the protected WebSocket and authorized uploads end to end, including CSRF, unauthenticated denial, and a recorded video encoded as H.264.
- Physical webcam capture, registered CCTV networking, automatic camera reconnection, and pre/post-roll evidence capture remain unverified or unfinished.

## Phase 7 · Operational workspace

- Added Command Centre, Camera Management, Model Laboratory, and System Health views driven by authorized backend queries. Live Monitor and Video Investigation remain directly accessible.
- The production frontend build and lint passed. Camera connection-state dashboards, multi-camera grids, administration consoles, and several requested workflow pages remain incomplete.

## Phase 8 · Candidate review and in-app response

- Camera-associated uploaded footage can create deduplicated review candidates from real inference. Candidates retain the registered property, floor and camera location and identify the source as an upload.
- Verified the independent-house workflow with an actual pedestrian-video zone candidate in an isolated test database. Checks covered retry suppression, unauthorized review, cross-property notification isolation, acknowledgement, manual escalation logging and resolution.
- Added incident, notification and manual emergency response views. Evidence storage, external notifications, escalation acknowledgements and broader administration remain incomplete.

## Phase 9 · Registered digital twin

- Added a database-driven schematic twin with property and floor selection, camera markers, active incident highlighting, exploded view, orbit controls, and a 2D list. It refreshes every 15 seconds.
- Verified that an actual inference candidate associated with a second-floor camera projects to that registered floor after review. This fixture used a pedestrian zone event rather than a smoke recording.
- Evidence playback in the twin, WebSocket incident updates, accurate camera fields of view, and the complete cinematic redesign remain unfinished.

## Phase 10 · Functional checks and security review

- Verified Chrome sign-in and live workspace reads, real annotated image upload, registered second-floor selection, and no Command Centre overflow at 390, 768, 1024, 1440, 1920 and 3840 px.
- Fixed the no-recipient incident-state length and verified it on the apartment fixture. Released pooled database connections during inference and rechecked the session and camera scope before persisting candidates.
- Verified unconfigured RTSP status and private address validation. Successful physical camera connections, the full scenario matrix, protected evidence and a full independent security audit remain outstanding.

## Phase 11 · Local runbooks and CI configuration

- Added Compose startup/shutdown automation, CI configuration and delivery documentation. Verified the native macOS services, PostgreSQL migration alignment, Compose parsing and local app tests.
- Docker Engine, Windows, GitHub Actions execution and cloud deployment remain unverified. The repository is suitable for a supervised media-upload demonstration. It is not production-ready.
