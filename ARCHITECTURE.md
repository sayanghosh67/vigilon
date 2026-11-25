# Architecture

- [Foundation architecture](docs/architecture.md) describes the original web, API, database and Redis topology.
- Next.js serves the public site and operator workspace. Authenticated SSR reads the backend using the session cookie. Allowlisted route handlers forward browser mutations and media with CSRF headers.
- The API enforces roles and property scopes, persists camera-associated observations and reviewed incidents in PostgreSQL, and creates recipient-isolated in-app notifications. Redis applies authentication and mutation throttles.
- The browser webcam sends binary JPEG frames over an authenticated API WebSocket. The API revalidates the session during the feed and relays frames to the private inference service.
- Inference verifies pretrained model hashes, samples media, tracks objects per session, and emits candidates. Bounded queues and frame limits constrain jobs. H.264 export uses FFmpeg.
- The digital twin uses registered floors and persisted incident context. A 15-second refresh keeps the 2D and optional WebGL views current.
- Registered stream ingestion and persistent evidence workers remain separate future components.
