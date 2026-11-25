# Phase 2 administration and security

## Provision the first administrator

From a trusted terminal, start the stack and create a real administrator after migrations finish. The command prompts for a password and records the provisioning in the audit log.

```sh
docker compose up --build --wait
docker compose exec api python -m vigilon_api.bootstrap_admin admin@example.org --name "Your Name"
```

Use your real administrator email address. The migrations create role and permission rows only. There are no built-in accounts or credentials. The integration suite labels its users as fixtures and creates them in a temporary schema.

Use the API schema at `/docs` to create properties, their apartment hierarchy, and their authorized stream references. For scripted administration, make requests with the configured web `Origin`, keep the session cookie from login in a protected cookie jar, and send the returned CSRF token as `X-CSRF-Token` on subsequent writes.

## Registration and access

| Role                               | Access                                                                                                                                                                                              |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Resident                           | Sign in and view their own membership status. Registration requires an existing house or apartment record. An administrator or assigned manager verifies occupancy before approving the membership. |
| Property owner or building manager | Read and manage cameras, and review resident membership applications, for explicitly assigned properties.                                                                                           |
| Approved authority                 | Read camera metadata in the jurisdiction verified by an administrator. The application has no authority permissions while pending.                                                                  |
| Surveillance operator              | Read camera metadata for explicitly assigned properties.                                                                                                                                            |
| Administrator                      | Provision properties and units, review authority and resident applications, assign manager and operator property access, and manage cameras and their authorized stream references.                 |

For an apartment, the applicant supplies building name, address, floor and flat number. For an independent house, the applicant supplies the property identifier and address. Both provide name, email and phone. Authority applicants provide contact details, department, official ID and jurisdiction. Reviewers must confirm the claimed details using the appropriate property or agency records before approval.

An authorized stream entry pairs a protocol and an opaque secret reference with one property. VIGILON validates camera registration and edits against that allowlist. Keep actual endpoints and credentials in the organization's secret store. Phase 2 records the configuration without opening streams.

## Session deployment settings

Use `VIGILON_ENV=production` and set `WEB_ORIGINS` to the exact trusted HTTPS frontend origin or origins. Terminate TLS at the frontend and keep the API, PostgreSQL and Redis on a private network. Local HTTP requires `VIGILON_ENV=development` and should use loopback. Apply migrations before deploying a new API version.

Passwords use Argon2id. Production cookies are HTTPS-only, HttpOnly, host-only and SameSite=Lax. PostgreSQL stores only the session token hash, and logout revokes the session. Sessions expire after eight hours. Authenticated writes require a session-derived CSRF token and an allowed origin. Redis applies account and peer throttles to sign-in, peer throttles to registration, and user throttles to authenticated writes. Behind Next.js, the API treats the proxy as its peer. Apply per-client throttles at the trusted ingress for a shared deployment. Configure ingress request timeouts and logging without credentials.

## Run the integration suite

Point the test variables at a disposable PostgreSQL database and Redis instance. The database user needs permission to create a schema. The test suite creates a temporary schema, applies migrations, and removes it afterward. Redis test keys expire automatically.

```sh
VIGILON_TEST_DATABASE_URL=postgresql://vigilon:vigilon_dev@127.0.0.1:5432/vigilon_test \
VIGILON_TEST_REDIS_URL=redis://127.0.0.1:6379/15 \
.venv/bin/python -m pytest -q
```

On Windows, set the same two variables with `$env:VARIABLE_NAME = "value"` and run `.\.venv\Scripts\python.exe -m pytest -q`.

Residents can sign in while their property is being verified. When a residence
is missing from the property inventory, the submitted address and unit details
are saved for administrator review. Administrators can list these records with
`GET /api/v1/residence-requests` and match a record after adding the correct
inventory with `POST /api/v1/residence-requests/{user_id}/match`. Matching creates
a pending membership. The usual membership approval remains required for access.
