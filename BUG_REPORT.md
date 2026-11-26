# VIGILON audit findings

| ID | Severity | Finding | Resolution and verification |
|---|---|---|---|
| VIG-01 | High | Before hydration, registration's named credentials could be included in a native GET submission. Early native navigation was observed on the login form. No real credentials were submitted in this test. | Both forms now use POST and keep submission disabled until hydrated. Playwright passed both no-JavaScript and interactive flows. |
| VIG-02 | Medium | Next.js could reject dev resources from loopback `127.0.0.1`, leaving controls visually present but unresponsive. | Adopted the existing workspace fix allowing the exact loopback hostname in development. Browser auth and webcam replay passed using that hostname. |
| VIG-03 | High | The smoke/fire detector missed visible fire on the house-fire sample and produced a smoke box on fog. | Reproduced locally. Requires labeled evaluation and model or decision-policy improvements. |
| VIG-04 | High | The road detector emitted false accident candidates on non-accident samples. | Reproduced locally. Human review remains required. |
| VIG-05 | High | Hosted inference has previously exhausted 512 MiB. This audit saw an initial readiness timeout and one bounded successful request after 43.565 seconds. | Hosted reliability and default-resolution video/WebSocket capacity remain unverified. No repeated restarts or paid upgrade. |
| VIG-06 | Low | Initial hosted browser viewport check detected horizontal overflow at 390 px. | Settled local layout fit. See the separate overflow repro for the settled hosted result. No layout patch based on a single timing-sensitive measurement. |
