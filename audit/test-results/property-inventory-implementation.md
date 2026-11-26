# Property inventory verification

Playwright signed in as an isolated administrator, created an apartment property, created North Tower, added floors 1 through 3, added flat 2B on the second floor, and verified the flat persisted after reloading. All writes used the Next.js workspace proxy, FastAPI and PostgreSQL. A separately registered resident received 403 from the inventory API. No production records were used.

The scope of this check was inventory creation and reading. Membership approval, inventory editing and deletion were outside this batch.

## Residence review

A second Playwright run registered an isolated apartment applicant before the property existed, created the property and flat through the UI, matched the request and approved it in the Properties workspace. The resident's session reported exactly one approved property membership. A separate registration against the same flat was rejected through the UI and reported a rejected membership. Hosted OpenAPI exposed the inventory endpoint and an anonymous inventory request returned 401. Hosted review is unverified.
