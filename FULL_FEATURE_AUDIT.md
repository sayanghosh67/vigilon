# VIGILON independent feature audit

26 November 2026. Baseline `30a9fad`.

This is a scoped verification, with incomplete coverage explicitly marked UNVERIFIED. The matrix inventories the requirements as listed, including repeated requirements across modules and test-evidence obligations. PASS rates count only PASS and exclude NOT APPLICABLE from each denominator. Hosted and local evidence are independent.

- **Local:** 473 listed requirements, 19.6% verified pass rate. 89 PASS, 51 PARTIAL, 3 FAIL, 17 MISSING, 6 BLOCKED, 288 UNVERIFIED, 19 NOT APPLICABLE.
- **Hosted:** 473 listed requirements, 3.7% verified pass rate. 17 PASS, 29 PARTIAL, 0 FAIL, 18 MISSING, 75 BLOCKED, 322 UNVERIFIED, 12 NOT APPLICABLE.

| Module | Listed | Local pass | Hosted pass |
|---|---:|---:|---:|
| PUBLIC WEBSITE AND NAVIGATION | 22 | 27.3% | 27.3% |
| PREMIUM UI/UX AND ANIMATIONS | 26 | 0.0% | 0.0% |
| AUTHENTICATION AND USER MANAGEMENT | 19 | 68.4% | 0.0% |
| ADMINISTRATOR PORTAL | 14 | 21.4% | 0.0% |
| RESIDENT PORTAL | 14 | 28.6% | 0.0% |
| AUTHORITY AND PROPERTY MANAGER PORTALS | 18 | 27.8% | 0.0% |
| CAMERA MANAGEMENT | 17 | 47.1% | 0.0% |
| LIVE CCTV AND WEBCAM MONITORING | 27 | 29.6% | 0.0% |
| AI MODEL VERIFICATION | 21 | 47.6% | 0.0% |
| REAL AI DETECTION SCENARIOS | 30 | 26.7% | 0.0% |
| IMAGE AND VIDEO INVESTIGATION | 22 | 18.2% | 0.0% |
| INCIDENT MANAGEMENT | 23 | 0.0% | 0.0% |
| LOCATION-AWARE NOTIFICATIONS | 23 | 0.0% | 0.0% |
| NOTIFICATION CENTRE | 16 | 0.0% | 0.0% |
| EMERGENCY RESPONSE | 11 | 0.0% | 0.0% |
| EVIDENCE VAULT | 14 | 0.0% | 0.0% |
| INTERACTIVE 3D DIGITAL TWIN | 19 | 0.0% | 0.0% |
| COMMAND CENTRE AND ANALYTICS | 19 | 0.0% | 0.0% |
| MODEL LABORATORY | 12 | 0.0% | 0.0% |
| DATABASE AND BACKEND | 19 | 41.2% | 26.3% |
| DEPLOYED WEBSITE VERIFICATION | 32 | 0.0% | 18.8% |
| SECURITY AND PRIVACY AUDIT | 21 | 0.0% | 0.0% |
| PERFORMANCE AND STABILITY | 13 | 30.8% | 0.0% |
| AUTOMATED TESTING | 12 | 75.0% | — |
| AUTOMATIC DEFECT RESOLUTION | 9 | 0.0% | 0.0% |

| Capability grouping | Listed | Local pass | Hosted pass |
|---|---:|---:|---:|
| Frontend | 166 | 21.1% | 3.6% |
| Backend | 124 | 32.8% | 4.0% |
| AI inference | 73 | 30.1% | 0.0% |
| Live monitoring | 44 | 36.4% | 0.0% |
| Incident management | 34 | 0.0% | 0.0% |
| Notifications | 39 | 0.0% | 0.0% |
| Evidence management | 14 | 0.0% | 0.0% |
| Digital twin | 19 | 0.0% | 0.0% |
| Security | 21 | 0.0% | 0.0% |
| Cloud deployment | 32 | 0.0% | 18.8% |

## Evidence and limits

- See the CSV for per-entry status and the evidence directory for the observed outputs.
- Fixture data stayed local. No external notifications, hardware access, or paid provisioning took place.
- A page loading is evidence of reachability only. Screenshots and small-sample AI tests are neither a production readiness test nor a model accuracy estimate.
