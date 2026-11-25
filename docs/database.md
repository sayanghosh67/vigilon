# Database entities

The PostgreSQL 17 baseline lives in [phase0_baseline.sql](../services/api/alembic/versions/phase0_baseline.sql). It creates the tables in a transaction and starts with zero rows. IDs are generated UUIDs. Timestamps use `timestamptz`.

| Entity           | Fields                                                                                                                                   | Constraints                                                                                                                                   |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `projects`       | `id`, `slug`, `name`, `created_at`                                                                                                       | Primary key `id`, unique lowercase slug, nonempty name.                                                                                       |
| `model_versions` | `id`, `model_key`, `version`, `artifact_uri`, `artifact_sha256`, `created_at`                                                            | Unique model key and version pair. Digest is lowercase hexadecimal SHA-256.                                                                   |
| `inference_jobs` | `id`, `project_id`, `model_version_id`, `idempotency_key`, `input_uri`, `status`, `result_uri`, `error_code`, `created_at`, `updated_at` | Foreign keys to project and model version. Unique idempotency key per project. Result URI is required for success and error code for failure. |

One project can own many jobs. Each job references exactly one model version. Foreign keys prevent deletion of referenced projects and model versions. Jobs are indexed by project and creation time, and by model version. Future write operations should update `updated_at` with each state transition and enforce legal transitions atomically. Phase 0 runs a connectivity query and defines no application write paths.

## Phase 2 schema

[Alembic revisions](../services/api/alembic/versions/) add the tables below. The migrations install roles and permissions and preserve existing model versions.

| Tables                                                                | Purpose and constraints                                                                                                                                                  |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `users`, `roles`, `permissions`, `role_permissions`, `login_sessions` | Unique normalized email, role-to-permission assignments, hashed password and session token, indexed session expiration.                                                  |
| `properties`, `buildings`, `floors`, `apartments`                     | Unique property identifiers and scoped building, floor, and flat labels. Composite foreign keys prevent cross-property assignments.                                      |
| `property_memberships`, `property_grants`, `authority_applications`   | Resident membership review, explicit property assignments for managers and operators, and recorded authority approvals.                                                  |
| `authorized_streams`, `cameras`, `camera_installation_history`        | Property-specific stream allowlist, unique camera codes, valid floor and stream assignment, and at most one open installation per camera.                                |
| `detection_events`, `incident_candidates`, `incidents`                | A detection references a camera and model version. Candidates reference detections and incidents reference candidates. Detection confidence is bounded from zero to one. |
| `notifications`, `evidence`, `review_decisions`, `dispatch_records`   | Records for incident recipients, evidence digests and URIs, candidate reviewer decisions, and incident dispatch.                                                         |
| `audit_logs`                                                          | Actor, action, target UUID, and timestamp for administrative, camera, and session changes.                                                                               |

The service records camera moves and retirement in the installation history using the same transaction as the camera update. Incident processing, notification delivery, and dispatch currently have schema definitions.
