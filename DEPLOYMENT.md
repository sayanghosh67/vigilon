# Deployment

The current frontend is Next.js App Router. Deploy it to a compatible Next.js host. Run the API and inference as separate persistent processes behind HTTPS and keep database, Redis and inference ports private. Continuous inference and WebSocket relay require persistent processes. Configure a reverse proxy for the live WebSocket URL and forward the public frontend Origin.

| Setting                                         | Purpose                                                                      |
| ----------------------------------------------- | ---------------------------------------------------------------------------- |
| `DATABASE_URL`, `REDIS_URL`                     | API database and Redis connection strings for native deployment.             |
| `VIGILON_ENV`, `WEB_ORIGINS`                    | Enable secure production cookie behavior and exact trusted frontend origins. |
| `API_BASE_URL`                                  | Backend URL for the Next.js server.                                          |
| `INFERENCE_BASE_URL`, `VIGILON_INFERENCE_TOKEN` | Private inference address and shared service credential.                     |
| `NEXT_PUBLIC_MONITOR_WS_URL`                    | Browser WebSocket endpoint, compiled into the Next.js build when set.        |
| `VIGILON_DEVICE`, `VIGILON_WEIGHTS`             | Optional runtime device and verified artifact directory.                     |
| `WEB_PORT`, `API_PORT`, `INFERENCE_PORT`        | Local Compose host ports.                                                    |

Use the repository Dockerfiles and Compose configuration for a local deployment. The GitHub workflow runs checks against disposable PostgreSQL and Redis services. No cloud deployment was performed. Obtain model and media licenses appropriate to the deployment.

Back up PostgreSQL with encrypted, access-controlled dumps. Test restore against a separate database before switching production services. Record the Alembic revision, model digests and configuration alongside each backup. Restore the application only after testing schema and service readiness.

For registered RTSP sources add `VIGILON_CAMERA_CONFIG` to the inference process and mount an operator-only JSON file. The application accepts only registered references mapped to RFC 1918 IPv4 RTSP endpoints. Enforce a separate egress firewall for approved camera addresses and ports. See the [camera configuration guide](services/inference/README.md#registered-rtsp-sources).

## Cloud deployment

The root `render.yaml` declares two free Docker web services for a capacity
trial. The API runs Alembic before accepting requests. The inference image
downloads the checksum-pinned publisher checkpoints during its Render build.
Render runs inference on CPU. Keep both services on a single worker process
until memory and concurrency have been measured.

- Set `DATABASE_URL` to the Neon direct PostgreSQL connection string with
  `sslmode=require` and `REDIS_URL` to the Upstash TLS Redis connection string.
- Set the same randomly generated `VIGILON_INFERENCE_TOKEN` on both Render
  services. Set the API's `INFERENCE_BASE_URL` to the inference service HTTPS
  origin. Set `WEB_ORIGINS` to the production frontend HTTPS origin.
- Import the private repository into Vercel with `apps/web` as the root
  directory and enable access to files outside the root for the npm
  workspace. Set `API_BASE_URL` to the API HTTPS origin on the Vercel server.

The free blueprint is for capacity verification. Render's free instances have
512 MB RAM, 0.1 CPU, idle spin-down, and ephemeral filesystems. Hosting workers
and persistent evidence requires separately provisioned resources. Test all
required checkpoints and actual inference within these limits before promoting
the trial.

Set `NEXT_PUBLIC_MONITOR_API_URL` to the API HTTPS origin and
`NEXT_PUBLIC_MONITOR_WS_URL` to the API's WSS `/api/v1/monitor/live` URL before
building the frontend. These endpoints use single-use, 60-second tickets
issued through the authenticated same-origin frontend. Media uploads go
directly to the API, avoiding Vercel's function payload limit. The API
validates the frontend origin and rechecks the user's session and permissions.
