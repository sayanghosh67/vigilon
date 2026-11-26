# VIGILON implementation continuation

The feature matrix is the current backlog. The independent audit reports describe the earlier baseline. Keep historical measurements separate from subsequent implementation evidence.

## Completed batch

- Self-service profile settings persist the signed-in user's full name and optional phone, with CSRF and audit logging.
- Camera Management uses the permission-scoped camera API for search, registration status and type filters, and 25-row pagination.
- Unknown URLs display a branded 404 page with a home link.
- See `audit/test-results/profile-cameras-implementation.md` for verification and deployment status.

## Resume here

Implement the administrator property inventory UI against `services/api/vigilon_api/administration.py`. Start with a scoped workspace route and the existing `Shell`, `backend` helper and workspace proxy allowlist. Wire administrator actions for property creation, buildings, floors, apartments, residence requests and membership approval. The backend already exposes the mutation endpoints. Inspect list/read coverage before adding any missing endpoints. Preserve backend permission checks and CSRF-protected mutations. Seed a new apartment property in the isolated browser stack, add three floors and a flat, register a resident, then verify that matching and approval update only that user's membership. Update only the corresponding tested matrix entries.

After that batch, prioritize incident evidence and notification delivery. The evidence metadata table is already present. Add private durable storage and authorized access before adding download and playback controls, then exercise retained evidence after restart. Keep automatic external dispatch disabled until there is explicit authorization and an approved test destination.

The last hosted inference audit measured a single bounded successful inference at 43.565 seconds alongside known 512 MiB OOM events. Compare smaller representative unannotated inputs with current accuracy and memory before claiming a cloud fix. No paid resources are authorized.
