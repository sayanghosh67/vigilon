# Property inventory verification

Playwright signed in as an isolated administrator, created an apartment property, created North Tower, added floors 1 through 3, added flat 2B on the second floor, and verified the flat persisted after reloading. All writes used the Next.js workspace proxy, FastAPI and PostgreSQL. A separately registered resident received 403 from the inventory API. No production records were used.

The scope of this check was inventory creation and reading. Membership approval, inventory editing and deletion were outside this batch.
