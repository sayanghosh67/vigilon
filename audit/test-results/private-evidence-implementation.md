# Private incident evidence verification

The video investigation form offers opt-in retention for a registered camera's source clip. A successful analysis stores the source only when its events create or match review candidates. The original clip is stored in PostgreSQL, deduplicated by SHA-256, and attached to the candidates in the same transaction. Unselected uploads and analyses with no matching events do not retain source bytes. Retention is limited to 16 MiB per clip and 128 MiB of unique source payloads in the database. This limit does not include database storage overhead.

The incident review page links to the private download. FastAPI checks the signed-in user's camera-read permission and property or jurisdiction scope before selecting bytes. The service verifies the stored hash before returning an attachment. Next.js forwards the existing session cookie and serves the upstream response with no-store and nosniff headers.

## Local results

- Applied Alembic revision `0007_candidate_evidence` to the isolated audit database.
- Submitted the [OpenCV pedestrian sample](https://github.com/opencv/opencv/blob/4.12.0/samples/data/vtest.avi) through the running Next.js upload endpoint, FastAPI and the real CPU inference service. The request analyzed eight seconds at three frames per second, with a full-frame person zone. The database recorded six candidate links and one retained source of 8,131,690 bytes.
- Compared the retained response through the Next.js proxy to the original file byte for byte. The SHA-256 was `45cddc9490be69345cbdab64ca583be65987e864ca408038e648db99e10516cf`. A separately started FastAPI process returned the identical source from the same PostgreSQL database. The incident page rendered the download link, and the anonymous proxy request returned HTTP 401.
- The PostgreSQL integration test passed for two candidates sharing one blob, retries attaching evidence to prior candidates, private headers, and unrelated property access returning 404.

An opt-in worker expires candidate references according to `VIGILON_EVIDENCE_RETENTION_DAYS`, deletes unreferenced blobs, and writes audit entries in the same transaction. PostgreSQL integration verification exercised one expired link sharing a live blob, last-reference cleanup, retained candidate metadata, system audit entries, and an idempotent rerun. Alembic revision `0008_evidence_retention` adds the age index. The worker has an optional Compose profile and is not running in the hosted deployment.

The retained file is available as a download. In-browser playback and operator-directed deletion are separate workflows. No production data was used.
