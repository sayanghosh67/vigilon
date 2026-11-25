# API contracts

The FastAPI service publishes its implemented OpenAPI specification at `/openapi.json` and Swagger UI at `/docs`. Health routes accept no inputs and respond with JSON.

| Method and path     | HTTP | Response                                                                    |
| ------------------- | ---- | --------------------------------------------------------------------------- |
| `GET /health/live`  | 200  | `{"status":"ok"}`                                                           |
| `GET /health/ready` | 200  | `{"status":"ready","checks":{"postgres":"ok","redis":"ok"}}`                |
| `GET /health/ready` | 503  | `{"status":"unavailable","checks":{"postgres":"ok","redis":"unavailable"}}` |

Each readiness check can independently be `ok` or `unavailable`. The status is `ready` only if both checks pass.

## Implemented v1 routes

All routes below are prefixed with `/api/v1`. Browser authentication uses the same-origin Next.js `/api/auth` bridge. Sign-in returns a session cookie and CSRF token. Protected writes require the cookie, a configured `Origin`, and `X-CSRF-Token`. Registration and sign-in require the configured origin.

| Method and path                                                                                                          | Purpose                                                                                    |
| ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| `POST /auth/register`                                                                                                    | Submit an apartment, house, or authority application. Returns 201 and pending status.      |
| `POST /auth/login`                                                                                                       | Sign in with an email and password.                                                        |
| `GET /auth/me`                                                                                                           | Read the signed-in profile, verification statuses, and CSRF token.                         |
| `POST /auth/logout`                                                                                                      | Revoke the session and clear the cookie.                                                   |
| `GET /properties`, `POST /properties`                                                                                    | List and create property records as administrator.                                         |
| `POST /properties/{property_id}/buildings`, `POST /buildings/{building_id}/floors`, `POST /floors/{floor_id}/apartments` | Set up an apartment property hierarchy.                                                    |
| `GET /properties/{property_id}/memberships`, `PUT /properties/{property_id}/memberships/{membership_id}/review`          | Review resident applications with `{"approved":true}` or `{"approved":false}`.             |
| `GET /authority-applications`, `PUT /authority-applications/{application_id}/review`                                     | Review authority applications as administrator.                                            |
| `PUT /properties/{property_id}/grants/{user_id}`, `DELETE /properties/{property_id}/grants/{user_id}`                    | Grant or revoke a manager's or operator's property access as administrator.                |
| `GET /properties/{property_id}/authorized-streams`, `POST /properties/{property_id}/authorized-streams`                  | List property-scoped stream references as a camera writer. Administrators approve entries. |
| `GET /cameras`, `POST /cameras`                                                                                          | List or create cameras within the caller's scope.                                          |
| `GET /cameras/{id}`, `PATCH /cameras/{id}`, `DELETE /cameras/{id}`                                                       | Read, edit, or retire a camera. Retirement preserves installation and detection records.   |
| `GET /cameras/{id}/installations`                                                                                        | Read installation history in the caller's scope, including retired cameras.                |

Camera listing supports `property_id`, `floor_id`, `active`, `camera_type`, `zone`, `search`, `limit`, and `offset`. It returns `items`, `total`, `limit`, and `offset`. Search matches code, location, and zone. Camera writes accept `stream: { protocol, secret_ref }`, which must match a property allowlist entry. Camera responses omit the reference. Protected requests can return 401 for missing or expired sessions, 403 for insufficient permissions or invalid CSRF, 404 for resources outside scope, 409 for conflicts, and 429 with `Retry-After` when limited.

## Planned inference job routes

These contracts define the initial job interface for a later phase.

| Method and path                                             | Request                                                                                                           | Success                                       |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| `POST /api/v1/projects/{project_id}/inference-jobs`         | UUID project ID, required `Idempotency-Key` header, JSON with `model_version_id` (UUID) and `input_uri` (string). | HTTP 202 with a job representation.           |
| `GET /api/v1/projects/{project_id}/inference-jobs/{job_id}` | UUID project and job IDs.                                                                                         | HTTP 200 with the current job representation. |

The job representation includes `id`, `project_id`, `model_version_id`, `status`, `result_uri`, `error_code`, `created_at`, and `updated_at`. Status is one of `queued`, `running`, `succeeded`, or `failed`. Result URI and error code are nullable. Timestamps are RFC 3339 UTC strings.

A repeated create request with the same project, key, and payload returns the same job. Reusing a key with a different payload returns HTTP 409. Validation failures return 422 and unknown resources return 404. Planned application errors use `{"error":{"code":"...","message":"..."}}`. Both job routes require authentication and project-scoped authorization when implemented.
