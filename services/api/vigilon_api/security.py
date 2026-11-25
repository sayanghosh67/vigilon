import hashlib
import hmac
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from secrets import token_urlsafe
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import DEFAULT_REDIS_URL, get_db
from .models import AuditLog, LoginSession, RolePermission, User

DB = Annotated[Session, Depends(get_db)]
PASSWORDS = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
DUMMY_HASH = PASSWORDS.hash(token_urlsafe(32))
SESSION_TTL = timedelta(hours=8)
RATE_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {count, redis.call('TTL', KEYS[1])}
"""


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def csrf_token(token: str) -> str:
    return hmac.digest(token.encode(), b"vigilon/csrf/v1", "sha256").hex()


def secure_cookie() -> bool:
    return os.getenv("VIGILON_ENV") != "development"


def cookie_name() -> str:
    return "__Host-vigilon_session" if secure_cookie() else "vigilon_dev_session"


def same_origin(request: Request):
    default = "" if secure_cookie() else "http://localhost:3000,http://127.0.0.1:3000"
    origins = {
        item.strip() for item in os.getenv("WEB_ORIGINS", default).split(",") if item.strip()
    }
    origin = request.headers.get("origin", "")
    if origin not in origins or (secure_cookie() and not origin.startswith("https://")):
        raise HTTPException(403, "Origin is not allowed")


@lru_cache
def redis_client(url: str):
    return Redis.from_url(
        url, socket_connect_timeout=1, socket_timeout=1, retry=Retry(NoBackoff(), 0)
    )


def rate_limit(key: str, limit: int, window: int = 60):
    try:
        count, ttl = redis_client(os.getenv("REDIS_URL", DEFAULT_REDIS_URL)).eval(
            RATE_SCRIPT, 1, f"vigilon:phase2:rate:{digest(key)}", window
        )
    except RedisError as exc:
        raise HTTPException(503, "Rate limiter unavailable") from exc
    if count > limit:
        raise HTTPException(429, "Too many requests", headers={"Retry-After": str(max(ttl, 1))})


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def verify_password(user: User | None, password: str) -> bool:
    try:
        PASSWORDS.verify(user.password_hash if user else DUMMY_HASH, password)
    except VerifyMismatchError:
        return False
    return bool(user and user.active)


@dataclass
class Principal:
    user: User
    session: LoginSession
    token: str


def session_principal(raw: str, db: Session) -> Principal:
    if not raw or len(raw) > 128:
        raise HTTPException(401, "Sign in required")
    row = db.execute(
        select(User, LoginSession)
        .join(LoginSession, LoginSession.user_id == User.id)
        .where(
            LoginSession.token_hash == digest(raw),
            LoginSession.expires_at > datetime.now(UTC),
            User.active.is_(True),
        )
    ).first()
    if row is None:
        raise HTTPException(401, "Sign in required")
    return Principal(row[0], row[1], raw)


def current_user(request: Request, response: Response, db: DB) -> Principal:
    response.headers["Cache-Control"] = "no-store"
    raw = request.cookies.get(cookie_name(), "")
    principal = session_principal(raw, db)
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        same_origin(request)
        supplied = request.headers.get("x-csrf-token", "")
        if not supplied.isascii() or not hmac.compare_digest(supplied, csrf_token(raw)):
            raise HTTPException(403, "CSRF token is invalid")
        rate_limit(f"mutation:{principal.user.id}", 60)
    return principal


Auth = Annotated[Principal, Depends(current_user)]


def require(db: Session, principal: Principal, permission: str):
    if db.get(RolePermission, (principal.user.role, permission)) is None:
        raise HTTPException(403, "Permission denied")


def audit(db: Session, actor: User | None, action: str, target_id):
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, target_id=target_id))


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Record conflicts with existing data") from exc


def flush(db: Session):
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Record conflicts with existing data") from exc
