# System architecture

## Phase 0 runtime

```mermaid
flowchart LR
    Browser --> Web["Next.js"]
    Web -->|GET /health/ready| API["FastAPI"]
    API -->|SELECT 1| DB["PostgreSQL"]
    API -->|PING| Redis["Redis"]
```

| Component  | Location                  | Responsibility                                             |
| ---------- | ------------------------- | ---------------------------------------------------------- |
| Web        | `apps/web`                | Render the status page and call the API from the server.   |
| API        | `services/api`            | Publish typed HTTP contracts and report dependency health. |
| PostgreSQL | `infrastructure/postgres` | Store project, model version, and job records.             |
| Redis      | `compose.yaml`            | Provide the operational Redis instance.                    |
| Tests      | `tests`                   | Exercise readiness responses and frontend status handling. |

The browser requests the page from Next.js. Next.js fetches readiness using its server-side `API_BASE_URL`, with a timeout and no cache. FastAPI returns separate PostgreSQL and Redis results and responds with HTTP 503 if either fails. The home page stays available and displays the failure. Liveness only checks that FastAPI can answer requests. Compose uses dependency health checks to order startup and persists PostgreSQL and Redis data in named volumes.

Local access is restricted to loopback by the Compose port bindings. The web process only receives the API URL. The API process receives the database and Redis connection settings. Health responses expose dependency status without forwarding exception messages or credentials. Swagger UI and OpenAPI are enabled for local contract inspection.

## Phase 2 runtime

The browser calls the Next.js same-origin authentication route. Next.js forwards only the allowed authentication actions to FastAPI. FastAPI issues a browser cookie and stores the session verifier in PostgreSQL. The authorization dependency reloads the user and effective role on every protected request. Camera queries include the caller's property or jurisdiction scope, and Redis applies distributed throttles to authentication and authenticated writes. Compose applies Alembic migrations before launching the API.

## Inference design for later phases

1. The API authenticates the caller, checks project access, resolves an immutable model version, and creates an idempotent job in PostgreSQL.
2. A dispatcher publishes the job ID through Redis after the database write commits. Add a transactional outbox before implementing dispatch so a crash between commit and publish can be retried.
3. The worker claims the job with a conditional update, calls the internal inference service, and stores the terminal outcome. Retries must tolerate duplicate delivery and preserve terminal states.
4. The inference service validates the artifact digest, loads the registered model, and writes output to artifact storage. Client polling reads job status from PostgreSQL.

PostgreSQL is the durable source of truth for jobs and model metadata. Redis carries transient delivery state. Artifact storage holds inputs, outputs, and model weights. Workers and inference instances can scale separately from the API. Deployments should introduce resource limits, access controls, secret management, backups, and correlated logs before exposing these services beyond local development. Track health probe latency, job age, queue depth, and inference failures when job processing is added.

## ML workspace

`ml/datasets` holds dataset metadata, `ml/notebooks` holds exploratory work, `ml/training` and `ml/evaluation` reserve reproducible pipeline entry points, and `ml/registry` defines model metadata. `ml/weights` is a local cache for verified artifacts. The registry starts empty.
