# Profile, camera discovery and 404 verification

- Isolated PostgreSQL and Redis with Alembic head. Python suite passed 20 tests. The profile test exercised CSRF rejection, rejection of role injection, cross-user isolation, persistence across sign-in and clearing an optional phone.
- Playwright saved the profile through Next.js and FastAPI, reloaded the account page, and confirmed both persisted values.
- Playwright created 26 isolated camera fixtures through the authorized API. The camera UI returned 25 and 1 results on successive pages. Search, camera type, enabled and disabled filters, and previous and next navigation were exercised.
- An unknown URL returned HTTP 404 and rendered the VIGILON home link.
- TypeScript, ESLint, 3 frontend tests, the production build, and Ruff passed.
- Hosted profile mutations and camera search are unverified without an authorized production workspace fixture.
