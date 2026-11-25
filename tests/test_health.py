import asyncio

import httpx
import pytest
from vigilon_api import main


def get(path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(request())


def test_liveness_is_independent_of_dependencies(monkeypatch):
    def unexpected_probe():
        pytest.fail("Liveness must not contact dependencies")

    monkeypatch.setattr(main, "check_postgres", unexpected_probe)
    monkeypatch.setattr(main, "check_redis", unexpected_probe)
    response = get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("postgres", "redis", "status_code", "status"),
    [
        ("ok", "ok", 200, "ready"),
        ("unavailable", "ok", 503, "unavailable"),
        ("ok", "unavailable", 503, "unavailable"),
        ("unavailable", "unavailable", 503, "unavailable"),
    ],
)
def test_readiness(monkeypatch, postgres, redis, status_code, status):
    monkeypatch.setattr(main, "check_postgres", lambda: postgres)
    monkeypatch.setattr(main, "check_redis", lambda: redis)
    response = get("/health/ready")
    assert response.status_code == status_code
    assert response.json() == {
        "status": status,
        "checks": {"postgres": postgres, "redis": redis},
    }
