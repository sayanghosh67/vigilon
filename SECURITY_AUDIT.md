# VIGILON security audit

## Verified in scope

Local regression tests exercised session cookie attributes, password hashing, stale and expired sessions, CSRF rejection, origin allowlisting, throttling, role isolation, camera access scope, oversized-body rejection and scoped single-use monitor tickets. Hosted anonymous `/api/auth/me` returned 401 and the browser was redirected from Command Centre to sign-in.

Fixed pre-hydration native form submission by declaring POST and blocking submission until the client handlers are ready. A no-JavaScript browser verified both guards. An interactive browser verified signup, logout and login.

`npm audit --json` reported zero advisories on the tested dependency graph. `pip check` passed dependency consistency. A Python package advisory scan, formal security certification and full data-isolation coverage remain outstanding. Evidence-vault ACLs and retention cannot be certified without a persistent vault.

Test activities used isolated local fixtures, approved public samples and bounded hosted checks. No external emergency contacts or real surveillance media were used.
