# VIGILON implementation continuation

The feature matrix is the current backlog. The independent audit reports describe the earlier baseline. Keep historical measurements separate from subsequent implementation evidence.

## Completed batch

- Self-service profile settings persist the signed-in user's full name and optional phone, with CSRF and audit logging.
- Camera Management uses the permission-scoped camera API for search, registration status and type filters, and 25-row pagination.
- The administrator can create and browse properties, buildings, floors and apartments through the new Properties workspace. Browser verification covered a three-floor building and a persisted apartment.
- Administrators can match residence requests and approve or reject scoped property memberships. Browser tests verified approved and rejected outcomes with separate fixture sessions.
- Unknown URLs display a branded 404 page with a home link.
- See `audit/test-results/profile-cameras-implementation.md` for verification and deployment status.

## Resume here

Wire administrator authority reviews into an operations workspace. FastAPI already provides `GET /authority-applications` and `PUT /authority-applications/{application_id}/review` in `services/api/vigilon_api/administration.py`. Add a permission-gated UI, narrowly allowlist the mutation in the workspace proxy, and run a separate isolated approve/reject browser flow. Then expose scoped membership review for property managers and add inventory editing with API validation and audit logging. The current Properties workspace covers administrator creation, browsing, residence matching and membership review.

After that batch, prioritize incident evidence and notification delivery. The evidence metadata table is already present. Add private durable storage and authorized access before adding download and playback controls, then exercise retained evidence after restart. Keep automatic external dispatch disabled until there is explicit authorization and an approved test destination.

The last hosted inference audit measured a single bounded successful inference at 43.565 seconds alongside known 512 MiB OOM events. Compare smaller representative unannotated inputs with current accuracy and memory before claiming a cloud fix. No paid resources are authorized.

## Current handoff

Implemented authority application and review, administrator directory and property grants, manager-scoped membership review, and resident membership requests. Added opt-in candidate evidence download and retention worker, webcam pause/resume, and reduced-memory inference. See the batch evidence before updating hosted statuses.

Continue with authorized evidence playback, evidence retention deployment and verification, a durable investigation job queue, and incident notification delivery tracking. For hosted inference, measure memory on Render before claiming reliability. A local memory reduction alone does not establish fit within 512 MiB. Then verify authenticated production workflows using an approved isolated workspace and permitted media.
