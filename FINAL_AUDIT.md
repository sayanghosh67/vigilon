# Final audit

This is a local implementation audit. See [TEST_REPORT.md](TEST_REPORT.md) for executed tests and their outcomes.

| Area                             | Result  | Observation                                                                                                                                                                                             |
| -------------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Sessions and CSRF                | PASS    | Confirmed authenticated media and WebSocket access, rejected anonymous access and missing CSRF. Renewal and revocation rely on the existing PostgreSQL session records.                                 |
| Role and property isolation      | PASS    | Exercised camera and review permissions and a cross-property notification denial in isolated integration tests. SQLAlchemy queries bind values.                                                         |
| Duplicate handling               | PASS    | Submitting the same camera-associated media and options twice produced no second candidates in the tested recording.                                                                                    |
| Unconfigured and invalid sources | PASS    | No stream credentials were returned. The RTSP resolver rejected public and link-local destinations and returned an explicit status for a missing reference.                                             |
| Connection and process security  | PARTIAL | RTSP must run behind an egress policy for approved addresses. No physical disconnect/reconnect exercise or deployment sandbox assessment was completed.                                                 |
| Uploaded media                   | PARTIAL | Verified JPEG and H.264 output and checked media-bounding code. Broader fuzzing, malware scanning, durable evidence access and retention are outstanding.                                               |
| Audit integrity                  | PARTIAL | Review, verification and manual escalation actions are recorded in PostgreSQL. Tamper-resistant or off-host audit retention is absent.                                                                  |
| Notification delivery            | PARTIAL | Recipient-isolated in-app delivery, read, acknowledgement and manual records are implemented. SMTP, browser push, SMS, webhook delivery and provider retries are absent.                                |
| Dependency checks                | PASS    | npm and both installed Python environments reported zero known advisories after upgrading pip, setuptools and PyTorch. Native MPS image and CPU image/video inference passed after the PyTorch upgrade. |
| Deployment security              | BLOCKED | Public HTTPS deployment, live infrastructure authorization, backups and restore exercises are unverified.                                                                                               |

The apartment no-recipient test initially failed because the database column was narrower than the workflow status. Migration 0005 widened it. The same workflow then passed and retained the incident in notification-pending state.

## Readiness

**Supervised demonstration: PARTIAL.** Real uploads, scoped data, model inference, human review and the twin can be demonstrated with isolated fixtures.

**Production deployment: BLOCKED.** Persistent evidence and retention, sustained and isolated live monitoring, external notification delivery, production testing, model quality evaluation, and an independent security review remain outstanding.
