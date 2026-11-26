# Worker service

The evidence maintenance worker runs as a separate process using the API image and database. Apply the API migrations first. Set `VIGILON_EVIDENCE_RETENTION_DAYS` to a number from 1 to 3650 only after approving the retention policy for this deployment.

```sh
python -m vigilon_api.evidence_worker
```

Add `--once` to process one batch. The continuous process checks once per minute and retries database failures at the next interval. Expiration, orphan cleanup and audit entries commit together. A database transaction lock prevents concurrent capture or worker processes from racing with cleanup. An evidence file stays available while any unexpired candidate references it.

With Compose, set the same policy in your environment and start the worker by name:

```sh
docker compose --profile evidence-retention up -d evidence-worker
```

The worker is opt-in and is not deployed by the current Render free-tier Blueprint. Job processing for unrelated workflows is separate.
