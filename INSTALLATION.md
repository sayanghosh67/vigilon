# Installation

Install Git, Node.js 24, Python 3.11 and Docker Desktop with Linux containers. From the repository root:

```sh
npm ci
npm run stack:up
```

The launcher copies the environment template if needed, creates an ignored local inference token, verifies or fetches the pinned models, and starts Compose with schema migration and health checks. Open the web app at [localhost:3000](http://localhost:3000), the API docs at [localhost:8000/docs](http://localhost:8000/docs), and the inference health endpoint at [localhost:8010/health/ready](http://localhost:8010/health/ready) with default ports.

```sh
docker compose exec api python -m vigilon_api.bootstrap_admin operator@example.org --name "Your Name"
npm run stack:down
```

The password prompt requires an interactive terminal. The shutdown command retains named volumes. [Host and Windows instructions](docs/setup.md) and [native inference setup](services/inference/README.md) cover the individual services. Local verification used native macOS processes. Docker Engine and Windows execution were unavailable during verification.

## Native macOS application processes

Start PostgreSQL 17 and Redis separately and create the database and role described in `.env.example`. Then run:

```sh
test -f .env || cp .env.example .env
python3.11 -m venv .venv
.venv/bin/python -m pip install -r services/api/requirements.txt
.venv/bin/python -m dotenv -f .env run -- .venv/bin/alembic -c services/api/alembic.ini upgrade head
npm ci
```

In separate terminals from the repository root, start the API and frontend:

```sh
.venv/bin/python -m uvicorn vigilon_api.main:app --app-dir services/api --env-file .env --no-proxy-headers --ws-max-size 2097152 --port 8000
```

```sh
node --env-file=.env ./node_modules/next/dist/bin/next dev apps/web
```

Start the third process using [native inference setup](services/inference/README.md). Use one hostname consistently for the frontend and APIs, especially when opening the webcam. Stop the foreground processes with Ctrl+C when finished.
