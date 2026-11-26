# VIGILON readiness decisions

| Intended use | Verdict | Basis |
|---|---|---|
| Local supervised demonstration | CONDITIONAL GO | Local sign-in, admin pages, camera replay with real smoke inference, annotated upload and benchmark video worked. Check physical webcam access and start the local services before a presentation. |
| Fully functional local application | NO-GO | Feature coverage is incomplete. Evidence persistence, comprehensive incident lifecycle tests and operational model validation remain outstanding. |
| Online demonstration | CONDITIONAL GO | The public site and API are reachable. Use the hosted site for the public UI, and use verified local inference for the detection portion. |
| Fully functional cloud application | NO-GO | No full hosted sign-in-to-media workflow verified. Prior memory failures, current latency and persistent service gaps remain. |
| Real-world production surveillance | NO-GO | Known unsafe detection misses and false positives, insufficient coverage and no field evaluation. |
| External emergency-service deployment | NO-GO | No authorized provider endpoints, verified delivery or operational sign-off. |

Priorities are production-safe inference sizing, a labeled error analysis for smoke/fire and traffic, durable evidence storage and a worker, then isolated hosted end-to-end testing and permission review. See the feature matrix for scoped coverage, distinct local and hosted rates, and unverified obligations.
