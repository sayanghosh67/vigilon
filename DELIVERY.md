# Delivery and feature status

| Phase                         | Status  | Verified or remaining scope                                                                                                                                                                                                                                                           |
| ----------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 5 · Unified inference         | PASS    | Real images and recorded video, annotated output, three verified models and camera-local tracking. Vehicle stopping includes prior movement and timestamp-based persistence.                                                                                                          |
| 6 · Media and live monitoring | PARTIAL | Authorized JPEG WebSocket, bounded media upload and H.264 annotation verified. Registered private RTSP configuration and reconnect path implemented. A physical stream and browser-permitted device session remain untested. Multi-camera grids and pre/post-roll storage are absent. |
| 7 · Website and dashboards    | PARTIAL | Existing public site plus real workspace views. Some separate portal, settings, and evidence pages, and fuller camera-management controls, remain unfinished.                                                                                                                         |
| 8 · Review and response       | PARTIAL | Actual inference candidates, camera location snapshot, human decisions, location-aware in-app notifications, acknowledgement, resolution, and local escalation log. Durable evidence, external channels, provider retries, and escalation acknowledgement are absent.                 |
| 9 · 3D digital twin           | PARTIAL | Registered floor highlight, schematic geometry, orbit controls and 2D access. Actual apartment smoke scenario, evidence preview and real-time twin WebSocket updates are outstanding.                                                                                                 |
| 10 · Audit                    | PARTIAL | Executed build, migration, dependency and functional tests. Full production security review and acceptance matrix remain incomplete.                                                                                                                                                  |
| 11 · Deployment and handoff   | PARTIAL | Compose automation, native instructions, Dockerfiles, and CI configuration. Windows, Docker Engine launch, remote CI and cloud deployment were untested.                                                                                                                              |

## Available pages

- Public: Home, Login, Registration.
- Workspace: Account, Command Centre, Live Monitor, Camera Management, Video Investigation, Incident Management, Notification Centre, Emergency Response, Digital Twin, Model Laboratory, Analytics, Audit Logs, System Health.
- Public About and Features material is section-based on Home. Distinct Resident, Authority, Property Manager, Admin, Settings and Evidence Vault routes remain unfinished.

## Run and demonstrate

- [Installation and default local URLs](INSTALLATION.md)
- [Required environment and deployment](DEPLOYMENT.md)
- [Register users and cameras](USER_GUIDE.md)
- [Run the detection demonstration](DEMO_GUIDE.md)
- [Available model weights](MODEL_REGISTRY.md) and [measured inference](services/inference/VERIFICATION.md)
- [Actual test results](TEST_REPORT.md) and [security findings](FINAL_AUDIT.md)

**Supervised demonstration: PARTIAL.** Use isolated accounts and authorized local recordings to demonstrate the verified workflow. **Production readiness: BLOCKED.**
