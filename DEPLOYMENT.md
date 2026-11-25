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
