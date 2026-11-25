import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

DEFAULT_DATABASE_URL = "postgresql://vigilon:vigilon_dev@127.0.0.1:5432/vigilon"
DEFAULT_REDIS_URL = "redis://127.0.0.1:6379/0"


def database_url():
    return make_url(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)).set(
        drivername="postgresql+psycopg"
    )


@lru_cache
def engine(url):
    return create_engine(
        url, pool_pre_ping=True, hide_parameters=True, connect_args={"connect_timeout": 3}
    )


def get_db():
    with Session(engine(database_url()), expire_on_commit=False) as session:
        yield session
