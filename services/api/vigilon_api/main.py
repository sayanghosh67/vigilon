import os
from typing import Literal

import psycopg
from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from . import administration, auth, cameras, incidents, monitor, workspace
from .db import DEFAULT_DATABASE_URL, DEFAULT_REDIS_URL
from .http_security import LimitApiBody


class Liveness(BaseModel):
    status: Literal["ok"]


class DependencyChecks(BaseModel):
    postgres: Literal["ok", "unavailable"]
    redis: Literal["ok", "unavailable"]


class Readiness(BaseModel):
    status: Literal["ready", "unavailable"]
    checks: DependencyChecks


def check_postgres() -> Literal["ok", "unavailable"]:
    try:
        with psycopg.connect(
            os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
            connect_timeout=2,
            options="-c statement_timeout=1000",
        ) as connection:
            connection.execute("SELECT 1")
    except (psycopg.Error, ValueError):
        return "unavailable"
    return "ok"


def check_redis() -> Literal["ok", "unavailable"]:
    try:
        with Redis.from_url(
            os.getenv("REDIS_URL", DEFAULT_REDIS_URL),
            socket_connect_timeout=1,
            socket_timeout=1,
            retry=Retry(NoBackoff(), 0),
        ) as client:
            return "ok" if client.ping() else "unavailable"
    except (RedisError, ValueError):
        return "unavailable"


app = FastAPI(title="VIGILON API", version="0.2.0")
app.add_middleware(LimitApiBody)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip() for origin in os.getenv("WEB_ORIGINS", "").split(",") if origin.strip()
    ],
    allow_methods=["POST"],
    allow_headers=["Authorization", "Content-Type"],
)
for router in (
    auth.router,
    administration.router,
    cameras.router,
    incidents.router,
    monitor.router,
    workspace.router,
):
    app.include_router(router, prefix="/api/v1")


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Do not echo passwords, contact details, or stream configuration from invalid requests.
    errors = [{"loc": error["loc"], "type": error["type"]} for error in exc.errors()]
    return JSONResponse(
        status_code=422, content={"detail": errors}, headers={"Cache-Control": "no-store"}
    )


@app.get("/health/live", response_model=Liveness)
def liveness() -> Liveness:
    return Liveness(status="ok")


@app.get("/health/ready", response_model=Readiness, responses={503: {"model": Readiness}})
def readiness(response: Response) -> Readiness:
    checks = DependencyChecks(postgres=check_postgres(), redis=check_redis())
    if checks.postgres == checks.redis == "ok":
        return Readiness(status="ready", checks=checks)
    response.status_code = 503
    return Readiness(status="unavailable", checks=checks)
