# Test report

Executed on 25 November 2026 against native macOS services, PostgreSQL 17 and Redis. All operational fixtures ran in an isolated database.

| Check                                                                                                              | Result                                                     |
| ------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| Frontend optimized build, lint, and TypeScript check                                                               | PASS                                                       |
| Web unit tests                                                                                                     | PASS, 3                                                    |
| Python suite with PostgreSQL and Redis configured                                                                  | PASS, 15                                                   |
| Alembic upgrade and ORM drift check                                                                                | PASS                                                       |
| Playwright sign-in, Command Centre data, and image upload to real inference                                        | PASS                                                       |
| Command Centre overflow at 390, 768, 1024, 1440, 1920 and 3840 px                                                  | PASS                                                       |
| Registered second-floor event projection and browser 2D selection                                                  | PASS                                                       |
| Unauthorized media and invalid CSRF denial, real JPEG WebSocket, H.264 export                                      | PASS                                                       |
| Actual test candidate retry deduplication, private notifications, acknowledgement, local escalation and resolution | PASS                                                       |
| Registered RTSP source missing and disallowed address checks                                                       | PASS                                                       |
| Physical webcam and live RTSP playback                                                                             | BLOCKED, no permitted device session or stream credentials |
| Full accessibility, evidence playback, reconnect recovery and emergency provider tests                             | PARTIAL, feature or coverage gaps                          |
| npm and installed Python dependency audits                                                                         | PASS, zero reported advisories after package updates       |
| Docker Compose configuration                                                                                       | PASS                                                       |
| Unified Compose launch                                                                                             | BLOCKED, Docker Engine unavailable                         |

The camera-based apartment projection used a second-floor person-zone candidate from a real recording. It proves location preservation, not smoke scenario A. The independent-house test exercised scenario C with a real pedestrian-zone candidate. No genuine road incident video or approved dispatch endpoint was available for scenario B. See [model verification](services/inference/VERIFICATION.md) for measured inference outputs.
