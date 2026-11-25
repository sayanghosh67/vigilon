# API documentation

[Foundation HTTP contracts](docs/api.md) cover authentication, camera CRUD, property administration and health. The API exposes OpenAPI at `http://localhost:8000/docs`.

| Route                                                        | Contract                                                                                                                                                           |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `POST /api/v1/monitor/image`                                 | Raw image, session and CSRF. Set `annotated=true` to include JPEG data in the response.                                                                            |
| `POST /api/v1/monitor/video`                                 | Raw video. Returns sampled detections or H.264 when `annotated=true`. With a scoped `camera_id` and JSON analysis, persistent events can create review candidates. |
| `WS /api/v1/monitor/live`                                    | Allowed browser Origin and active session required. Sends a JSON result for each accepted binary frame.                                                            |
| `GET /api/v1/workspace/summary`, `/inference`, `/twin`       | Authorized operational counts, model availability, and registered property projection.                                                                             |
| `GET /api/v1/incidents/candidates`                           | Scoped observations with review status and captured location.                                                                                                      |
| `POST /api/v1/incidents/candidates/{id}/review`              | Review with decision and reason. Approval persists an incident and in-app notifications for eligible users.                                                        |
| `GET /api/v1/notifications`                                  | Notification history for the caller only.                                                                                                                          |
| `POST /api/v1/notifications/{id}/read`, `/acknowledge`       | Owner-scoped actions.                                                                                                                                              |
| `POST /api/v1/incidents/{id}/resolve`, `/manual-escalations` | Scoped resolution or local escalation record.                                                                                                                      |

[Inference service contracts](services/inference/README.md) document device settings, media limits and confidence semantics.
