# Developer setup

Use Git and Docker Desktop with Linux containers. On Windows, enable the WSL 2 backend and use PowerShell for the commands below. On macOS, use Terminal and install the Docker Desktop build for your Mac's architecture. Start Docker Desktop and run the commands from the repository root.

## Start all services

Copy the environment template on macOS:

```sh
cp .env.example .env
```

Or copy it in Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Then run on either platform:

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps
docker compose exec postgres psql -U vigilon -d vigilon -c "SELECT 1;"
docker compose exec redis redis-cli ping
```

Use your configured PostgreSQL role and database in the verification command if you changed the defaults. Open [the web app](http://localhost:3000) and confirm that it shows **API status: Ready**. [API readiness](http://localhost:8000/health/ready) should report both dependencies as `ok`. Interactive API documentation is available at [Swagger UI](http://localhost:8000/docs).

Run `docker compose down` to stop the stack and keep its data. The Compose migration service creates or upgrades the PostgreSQL schema before the API starts. Existing Phase 0 data stays in place. Compose binds published ports to loopback. Change the host port values in `.env` if a port is in use.

## Run the apps on the host

Install Node.js 24 and Python 3.11. Start PostgreSQL and Redis with `docker compose up -d --wait postgres redis`, then apply migrations with `docker compose run --rm migrate`. Update the host URLs in `.env` if you changed the dependency ports or credentials. The example credentials are for local development. Use URL-safe PostgreSQL values in Compose because it interpolates the credentials into a connection URI. The Docker API and web services use internal service addresses, so the host URLs apply only to host-run apps.

On macOS, run:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r services/api/requirements-dev.txt
.venv/bin/python -m uvicorn vigilon_api.main:app --app-dir services/api --env-file .env --no-proxy-headers --reload
```

On Windows PowerShell, run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r services/api/requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn vigilon_api.main:app --app-dir services/api --env-file .env --no-proxy-headers --reload
```

In a separate terminal on either platform, run:

```sh
npm ci
node --env-file=.env ./node_modules/next/dist/bin/next dev apps/web
```

The host commands default to port 8000 for Uvicorn and 3000 for Next.js. If you change the API bind port, pass `--port` to Uvicorn and update `API_BASE_URL`. Pass `--port` to Next.js to change its host port.

## Quality checks

```sh
npm run lint
npm run format:check
npm run test
npm run build
npm run typecheck
```

After installing Python development dependencies, run the following on macOS. On Windows replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```sh
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m pytest
```

Use `npm run format` and `python -m ruff format .` to apply formatting. npm versions are pinned in the workspace manifests and resolved in `package-lock.json`. Python requirements pin runtime and development dependencies separately.

See [Phase 2 administration and security](phase-2.md) for first administrator setup, production cookie settings, and PostgreSQL/Redis integration tests.
