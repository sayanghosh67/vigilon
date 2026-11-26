"""Integration fixtures are created only in a temporary schema of the opt-in test database."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from vigilon_api.db import database_url, engine
from vigilon_api.main import app
from vigilon_api.models import AuditLog, CameraInstallation, LoginSession, User
from vigilon_api.security import PASSWORDS

ROOT = "/api/v1"
ORIGIN = "https://vigilon.test"
PASSWORD = "integration-only secret 632"


class Browser:
    def __init__(self):
        self.cookies = httpx.Cookies()
        self.peer = uuid4().hex
        self.csrf = ""

    def request(self, method, path, *, origin=ORIGIN, csrf=None, **kwargs):
        async def send():
            transport = httpx.ASGITransport(app=app, client=(self.peer, 34567))
            headers = {"Origin": origin, "X-CSRF-Token": self.csrf if csrf is None else csrf}
            async with httpx.AsyncClient(
                transport=transport, base_url=ORIGIN, cookies=self.cookies, headers=headers
            ) as client:
                response = await client.request(method, ROOT + path, **kwargs)
                self.cookies = client.cookies
                return response

        return asyncio.run(send())

    def login(self, email, password=PASSWORD):
        result = self.request("POST", "/auth/login", json={"email": email, "password": password})
        if result.status_code == 200:
            self.csrf = result.json()["csrf_token"]
        return result


@pytest.fixture(scope="module", autouse=True)
def integration_database():
    postgres = os.getenv("VIGILON_TEST_DATABASE_URL")
    redis = os.getenv("VIGILON_TEST_REDIS_URL")
    if not postgres or not redis:
        pytest.skip("Set VIGILON_TEST_DATABASE_URL and VIGILON_TEST_REDIS_URL")
    name = f"phase2_test_{uuid4().hex}"
    base = make_url(postgres).set(drivername="postgresql+psycopg")
    with engine(base).begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {name}"))
    scoped = base.update_query_dict({"options": f"-csearch_path={name}"})
    try:
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("DATABASE_URL", scoped.render_as_string(hide_password=False))
            patch.setenv("REDIS_URL", redis)
            patch.setenv("WEB_ORIGINS", ORIGIN)
            patch.setenv("VIGILON_ENV", "production")
            config = Config(str(Path(__file__).parents[1] / "services/api/alembic.ini"))
            command.upgrade(config, "head")
            yield
    finally:
        engine(scoped).dispose()
        with engine(base).begin() as connection:
            connection.execute(text(f"DROP SCHEMA {name} CASCADE"))


def accepted(response, status=201):
    assert response.status_code == status, response.text
    return response.json()


@pytest.fixture
def admin():
    email = f"admin-{uuid4().hex}@example.com"
    with Session(engine(database_url())) as db:
        db.add(
            User(
                email=email,
                full_name="Integration Admin",
                role="admin",
                password_hash=PASSWORDS.hash(PASSWORD),
            )
        )
        db.commit()
    browser = Browser()
    accepted(browser.login(email), 200)
    return browser


def create_property(admin, kind="house", jurisdiction="north"):
    identifier = f"property-{uuid4().hex}"
    address = f"{identifier} Example Road"
    data = {
        "identifier": identifier,
        "address": address,
        "kind": kind,
        "jurisdiction": jurisdiction,
    }
    property_id = accepted(admin.request("POST", "/properties", json=data))["id"]
    accepted(
        admin.request(
            "POST",
            f"/properties/{property_id}/authorized-streams",
            json={"protocol": "rtsp", "secret_ref": "fixture_stream_ref"},
        )
    )
    return property_id, data


def registration(kind, **fields):
    return {
        "kind": kind,
        "full_name": "Integration Fixture",
        "phone": "+91 555 0100",
        "email": f"{kind}-{uuid4().hex}@example.com",
        "password": PASSWORD,
        **fields,
    }


def register_house(admin):
    property_id, data = create_property(admin)
    payload = registration("house", property_identifier=data["identifier"], address=data["address"])
    browser = Browser()
    user_id = accepted(browser.request("POST", "/auth/register", json=payload))["user_id"]
    accepted(browser.login(payload["email"]), 200)
    return browser, user_id, property_id, payload


def camera_payload(property_id, **fields):
    return {
        "code": f"CAM-{uuid4().hex.upper()}",
        "camera_type": "fixed",
        "property_id": property_id,
        "location": "Entrance",
        "zone": "North gate",
        "stream": {"protocol": "rtsp", "secret_ref": "fixture_stream_ref"},
        **fields,
    }


def test_registration_session_and_csrf(admin):
    resident, user_id, property_id, payload = register_house(admin)
    me = accepted(resident.request("GET", "/auth/me"), 200)
    assert me["memberships"] == [{"property_id": property_id, "status": "pending"}]
    with Session(engine(database_url())) as db:
        user = db.get(User, UUID(user_id))
        assert user.password_hash.startswith("$argon2id$")
        session = db.scalar(select(LoginSession).where(LoginSession.user_id == user.id))
        raw = resident.cookies.get("__Host-vigilon_session")
        assert raw and session.token_hash != raw
    assert resident.request("POST", "/auth/logout", csrf="bad").status_code == 403
    assert (
        resident.request("POST", "/auth/logout", origin="https://another.test").status_code == 403
    )
    assert resident.request("POST", "/auth/logout").status_code == 204
    assert resident.request("GET", "/auth/me").status_code == 401
    stolen = Browser()
    stolen.cookies.set("__Host-vigilon_session", raw)
    assert stolen.request("GET", "/auth/me").status_code == 401
    assert resident.login(payload["email"], "incorrect").status_code == 401
    result = resident.login(payload["email"])
    cookie = result.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("secure", "httponly", "path=/", "samesite=lax"))
    with Session(engine(database_url())) as db:
        db.execute(
            update(LoginSession)
            .where(LoginSession.user_id == UUID(user_id))
            .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
        db.commit()
    assert resident.request("GET", "/auth/me").status_code == 401


def test_apartment_membership_must_be_reviewed(admin):
    property_id, data = create_property(admin, "apartment")
    building = accepted(
        admin.request("POST", f"/properties/{property_id}/buildings", json={"name": "Elm Tower"})
    )["id"]
    floor = accepted(admin.request("POST", f"/buildings/{building}/floors", json={"label": "3"}))[
        "id"
    ]
    flat = accepted(
        admin.request("POST", f"/floors/{floor}/apartments", json={"flat_number": "3B"})
    )["id"]
    payload = registration(
        "apartment", building_name="Elm Tower", address=data["address"], floor="3", flat_number="3B"
    )
    browser = Browser()
    unmatched = registration(
        "apartment", building_name="Elm Tower", address=data["address"], floor="3", flat_number="9B"
    )
    pending = Browser()
    accepted(pending.request("POST", "/auth/register", json=unmatched))
    accepted(pending.login(unmatched["email"]), 200)
    assert accepted(pending.request("GET", "/auth/me"), 200)["residence_matching_pending"]
    assert (
        browser.request("POST", "/auth/register", json=payload | {"role": "admin"}).status_code
        == 422
    )
    assert (
        PASSWORD
        not in browser.request("POST", "/auth/register", json=payload | {"role": "admin"}).text
    )
    assert accepted(browser.request("POST", "/auth/register", json=payload))["status"] == "pending"
    assert browser.request("POST", "/auth/register", json=payload).status_code == 409
    accepted(browser.login(payload["email"]), 200)
    queue = f"/properties/{property_id}/memberships"
    member = accepted(admin.request("GET", queue), 200)[0]
    assert member["apartment_id"] == flat
    path = f"{queue}/{member['id']}/review"
    assert browser.request("PUT", path, json={"approved": True}).status_code == 403
    assert (
        accepted(admin.request("PUT", path, json={"approved": True}), 200)["status"] == "approved"
    )
    assert (
        accepted(browser.request("GET", "/auth/me"), 200)["memberships"][0]["status"] == "approved"
    )


def test_authority_approval_and_jurisdiction(admin):
    north, _ = create_property(admin, jurisdiction="north")
    south, _ = create_property(admin, jurisdiction="south")
    cameras = [
        accepted(admin.request("POST", "/cameras", json=camera_payload(prop)))
        for prop in (north, south)
    ]
    payload = registration(
        "authority", department="Municipal", official_id=uuid4().hex, jurisdiction="NORTH"
    )
    applicant = Browser()
    user = accepted(applicant.request("POST", "/auth/register", json=payload))
    assert accepted(applicant.login(payload["email"]), 200)["role"] == "applicant"
    assert applicant.request("GET", "/cameras").status_code == 403
    assert applicant.request("GET", "/authority-applications").status_code == 403
    rows = accepted(admin.request("GET", "/authority-applications"), 200)
    application = next(item for item in rows if item["user_id"] == user["user_id"])
    url = f"/authority-applications/{application['id']}/review"
    assert applicant.request("PUT", url, json={"approved": True}).status_code == 403
    assert accepted(admin.request("PUT", url, json={"approved": True}), 200)["status"] == "approved"
    assert accepted(applicant.request("GET", "/auth/me"), 200)["role"] == "authority"
    assert applicant.request("GET", f"/cameras/{cameras[0]['id']}").status_code == 200
    assert applicant.request("GET", f"/cameras/{cameras[1]['id']}").status_code == 404
    assert applicant.request("POST", "/cameras", json=camera_payload(north)).status_code == 403


def test_camera_crud_scope_and_history(admin):
    manager, user_id, property_id, _ = register_house(admin)
    operator, operator_id, other_property, _ = register_house(admin)
    assert Browser().request("GET", "/cameras").status_code == 401
    assert manager.request("GET", "/cameras").status_code == 403
    grant = f"/properties/{property_id}/grants/{user_id}"
    accepted(admin.request("PUT", grant, json={"role": "manager"}), 200)
    accepted(
        admin.request(
            "PUT", f"/properties/{property_id}/grants/{operator_id}", json={"role": "operator"}
        ),
        200,
    )
    payload = camera_payload(property_id)
    assert manager.request("POST", "/cameras", json=payload, csrf="").status_code == 403
    alien = payload | {"property_id": other_property}
    assert manager.request("POST", "/cameras", json=alien).status_code == 404
    assert operator.request("POST", "/cameras", json=payload).status_code == 403
    unapproved = payload | {"stream": {"protocol": "rtsp", "secret_ref": "unapproved"}}
    assert manager.request("POST", "/cameras", json=unapproved).status_code == 422
    assert (
        manager.request(
            "POST", f"/properties/{property_id}/authorized-streams", json=unapproved["stream"]
        ).status_code
        == 403
    )
    response = accepted(manager.request("POST", "/cameras", json=payload))
    assert "secret_ref" not in str(response)
    camera_id = response["id"]
    url = f"/cameras/{camera_id}"
    assert manager.request("POST", "/cameras", json=payload).status_code == 409
    found = accepted(
        operator.request(
            "GET",
            "/cameras",
            params={
                "property_id": property_id,
                "search": "entrance",
                "active": "true",
                "limit": 1,
            },
        ),
        200,
    )
    assert found["total"] == 1 and found["items"][0]["id"] == camera_id
    assert accepted(operator.request("GET", "/cameras", params={"offset": 1}), 200)["items"] == []
    assert accepted(operator.request("GET", "/cameras", params={"search": "%"}), 200)["total"] == 0
    assert operator.request("PATCH", url, json={"active": False}).status_code == 403
    assert manager.request("PATCH", url, json={"property_id": other_property}).status_code == 404
    assert manager.request("PATCH", url, json={"floor_id": str(uuid4())}).status_code == 422
    assert manager.request("PATCH", url, json={"zone": None}).status_code == 422
    assert (
        accepted(manager.request("PATCH", url, json={"zone": "Rear", "active": False}), 200)[
            "active"
        ]
        is False
    )
    installs = accepted(manager.request("GET", f"{url}/installations"), 200)
    assert len(installs) == 2 and sum(item["ended_at"] is None for item in installs) == 1
    assert manager.request("DELETE", url).status_code == 204
    assert manager.request("GET", url).status_code == 404
    retired = accepted(manager.request("GET", f"{url}/installations"), 200)
    assert len(retired) == 2 and all(item["ended_at"] for item in retired)
    assert admin.request("DELETE", grant).status_code == 204
    assert accepted(manager.request("GET", "/cameras"), 200)["total"] == 0
    with Session(engine(database_url())) as db:
        id_ = UUID(camera_id)
        assert (
            len(
                db.scalars(
                    select(CameraInstallation).where(
                        CameraInstallation.camera_id == id_,
                        CameraInstallation.ended_at.is_not(None),
                    )
                ).all()
            )
            == 2
        )
        actions = db.scalars(select(AuditLog.action).where(AuditLog.target_id == id_)).all()
        assert set(actions) == {"camera.created", "camera.updated", "camera.retired"}


def test_origin_rate_limits_and_invalid_input():
    browser = Browser()
    email = f"unknown-{uuid4().hex}@example.com"
    assert (
        browser.request(
            "POST",
            "/auth/login",
            json={"email": email, "password": PASSWORD},
            origin="https://another.test",
        ).status_code
        == 403
    )
    for _ in range(10):
        assert browser.login(email).status_code == 401
    response = browser.login(email)
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0


def test_body_limit_rejects_oversized_request():
    response = Browser().request("POST", "/auth/register", json={"payload": "x" * 16_384})
    assert response.status_code == 413


def test_verified_incident_with_no_recipients_is_retained(admin):
    from vigilon_api.incidents import persist_observations
    from vigilon_api.models import Camera
    from vigilon_api.security import session_principal

    property_id, _ = create_property(admin, jurisdiction=f"empty-{uuid4().hex}")
    camera_id = accepted(admin.request("POST", "/cameras", json=camera_payload(property_id)))["id"]
    # Workflow fixture only. Actual model and media transport are verified separately.
    frames = {
        "frames": [{"events": [{"type": "motion_incident_candidate", "timestamp_seconds": 2.0}]}]
    }
    raw = admin.cookies.get("__Host-vigilon_session")
    with Session(engine(database_url()), expire_on_commit=False) as db:
        principal = session_principal(raw, db)
        camera = db.get(Camera, UUID(camera_id))
        candidate = persist_observations(db, principal, camera, "a" * 64, frames, [])[0]
    result = accepted(
        admin.request(
            "POST",
            f"/incidents/candidates/{candidate}/review",
            json={
                "decision": "approve",
                "reason": "Integration fixture review",
            },
        ),
        200,
    )
    assert result["in_app_recipients"] == 0
    assert result["status"] == "notification_pending"


def test_monitor_ticket_scope_and_single_use(admin):
    browser = admin
    ticket_url = "/monitor/ticket/video"
    assert browser.request("POST", ticket_url, csrf="invalid").status_code == 403
    ticket = accepted(browser.request("POST", ticket_url), 200)["ticket"]
    headers = {"Authorization": f"Bearer {ticket}"}
    assert browser.request("POST", "/monitor/image", headers=headers).status_code == 401
    # A bad camera parameter tests authorization without an inference dependency.
    path = "/monitor/video?camera_id=not-a-uuid"
    assert browser.request("POST", path, headers=headers).status_code == 422
    assert browser.request("POST", path, headers=headers).status_code == 401


def test_unmatched_resident_can_sign_in_and_be_matched(admin):
    browser = Browser()
    identifier = f"unlisted-{uuid4().hex}"
    payload = registration("house", property_identifier=identifier, address="24 Example Road")
    user_id = accepted(browser.request("POST", "/auth/register", json=payload))["user_id"]
    accepted(browser.login(payload["email"]), 200)
    me = accepted(browser.request("GET", "/auth/me"), 200)
    assert me["residence_matching_pending"] and not me["memberships"]
    assert browser.request("GET", "/residence-requests").status_code == 403
    assert any(
        row["user_id"] == user_id
        for row in accepted(admin.request("GET", "/residence-requests"), 200)
    )
    match = f"/residence-requests/{user_id}/match"
    assert admin.request("POST", match).status_code == 409
    record = {"identifier": identifier, "address": payload["address"], "kind": "house"}
    property_id = accepted(
        admin.request("POST", "/properties", json=record | {"jurisdiction": "north"})
    )["id"]
    accepted(admin.request("POST", match), 200)
    assert admin.request("POST", match).status_code == 404
    me = accepted(browser.request("GET", "/auth/me"), 200)
    assert not me["residence_matching_pending"]
    assert me["memberships"] == [{"property_id": property_id, "status": "pending"}]


def test_public_signup_starts_a_session_without_verification():
    browser = Browser()
    payload = registration("public")
    del payload["phone"]
    result = browser.request("POST", "/auth/register", json=payload)
    account = accepted(result)
    assert account["status"] == "active" and account["role"] == "resident"
    assert "__Host-vigilon_session" in result.headers["set-cookie"]
    me = accepted(browser.request("GET", "/auth/me"), 200)
    assert not me["residence_matching_pending"]
    assert not me["memberships"] and me["authority_status"] is None
    assert browser.request("GET", "/residence-requests").status_code == 403
    assert browser.request("POST", "/auth/register", json=payload).status_code == 409
    assert browser.request("POST", "/auth/logout", csrf=me["csrf_token"]).status_code == 204
    accepted(browser.login(payload["email"]), 200)


def test_resident_webcam_ticket_cannot_open_registered_camera_or_upload():
    from fastapi import HTTPException
    from vigilon_api.monitor import authorize_socket, redeem_ticket

    browser = Browser()
    payload = registration("public")
    del payload["phone"]
    accepted(browser.request("POST", "/auth/register", json=payload))
    browser.csrf = accepted(browser.request("GET", "/auth/me"), 200)["csrf_token"]
    for purpose in ("live", "image", "video"):
        assert browser.request("POST", f"/monitor/ticket/{purpose}").status_code == 403
    ticket = accepted(browser.request("POST", "/monitor/ticket/webcam"), 200)["ticket"]
    with pytest.raises(HTTPException, match="Invalid or expired monitoring ticket"):
        redeem_ticket(ticket, "live")
    authorize_socket(redeem_ticket(ticket, "webcam"))


def test_profile_update_is_session_scoped_and_csrf_protected():
    owner, other = Browser(), Browser()
    owner_payload, other_payload = registration("public"), registration("public")
    for browser, payload in ((owner, owner_payload), (other, other_payload)):
        del payload["phone"]
        accepted(browser.request("POST", "/auth/register", json=payload))
        browser.csrf = accepted(browser.request("GET", "/auth/me"), 200)["csrf_token"]

    changes = {"full_name": "Updated resident", "phone": "+12025550109"}
    assert owner.request("POST", "/auth/profile", csrf="invalid", json=changes).status_code == 403
    assert (
        owner.request("POST", "/auth/profile", json=changes | {"role": "admin"}).status_code == 422
    )
    updated = accepted(owner.request("POST", "/auth/profile", json=changes), 200)
    assert updated["role"] == "resident"
    assert updated["email"] == owner_payload["email"]
    assert updated["full_name"] == changes["full_name"]
    assert updated["phone"] == changes["phone"]
    assert accepted(other.request("GET", "/auth/me"), 200)["phone"] is None
    accepted(owner.login(owner_payload["email"]), 200)
    assert accepted(owner.request("GET", "/auth/me"), 200)["phone"] == changes["phone"]
    cleared = accepted(owner.request("POST", "/auth/profile", json=changes | {"phone": None}), 200)
    assert cleared["phone"] is None


def test_manager_property_listing_and_membership_review_are_grant_scoped(admin):
    manager, manager_id, property_id, _ = register_house(admin)
    resident, resident_id, other_id, _ = register_house(admin)
    assert manager.request("GET", "/properties").status_code == 403
    accepted(
        admin.request(
            "PUT", f"/properties/{property_id}/grants/{manager_id}", json={"role": "manager"}
        ),
        200,
    )
    assert [row["id"] for row in accepted(manager.request("GET", "/properties"), 200)] == [
        property_id
    ]
    assert manager.request("GET", f"/properties/{other_id}/memberships").status_code == 404
    assert manager.request("GET", f"/properties/{property_id}/inventory").status_code == 403
    own_pending = accepted(manager.request("GET", f"/properties/{property_id}/memberships"), 200)
    own = next(row for row in own_pending if row["user_id"] == manager_id)
    own_url = f"/properties/{property_id}/memberships/{own['id']}/review"
    assert manager.request("PUT", own_url, json={"approved": True}).status_code == 403
    accepted(
        admin.request(
            "PUT", f"/properties/{other_id}/grants/{manager_id}", json={"role": "manager"}
        ),
        200,
    )
    other_pending = accepted(manager.request("GET", f"/properties/{other_id}/memberships"), 200)
    member = next(row for row in other_pending if row["user_id"] == resident_id)
    review_url = f"/properties/{other_id}/memberships/{member['id']}/review"
    assert accepted(manager.request("PUT", review_url, json={"approved": True}), 200) == {
        "status": "approved"
    }
    assert accepted(resident.request("GET", "/auth/me"), 200)["memberships"] == [
        {"property_id": other_id, "status": "approved"}
    ]


def test_user_directory_requires_admin_and_filters_by_role_and_search(admin):
    resident, user_id, _, payload = register_house(admin)
    assert resident.request("GET", "/users").status_code == 403
    rows = accepted(
        admin.request("GET", "/users", params={"search": payload["email"], "role": "resident"}),
        200,
    )
    assert len(rows) == 1
    assert rows[0]["id"] == user_id
    assert set(rows[0]) == {"id", "email", "full_name", "role", "active"}
    assert (
        accepted(
            admin.request("GET", "/users", params={"search": payload["email"], "role": "admin"}),
            200,
        )
        == []
    )


def test_signed_in_resident_can_request_membership_without_registering_again(admin):
    property_id, details = create_property(admin)
    browser = Browser()
    payload = registration("public")
    del payload["phone"]
    accepted(browser.request("POST", "/auth/register", json=payload))
    browser.csrf = accepted(browser.request("GET", "/auth/me"), 200)["csrf_token"]
    residence = {
        "kind": "house",
        "address": details["address"],
        "property_identifier": details["identifier"],
    }
    assert (
        browser.request("POST", "/auth/residence", json=residence, csrf="wrong").status_code == 403
    )
    assert (
        browser.request("POST", "/auth/residence", json=residence | {"role": "manager"}).status_code
        == 422
    )
    me = accepted(browser.request("POST", "/auth/residence", json=residence))
    assert me["memberships"] == [{"property_id": property_id, "status": "pending"}]
    assert browser.request("POST", "/auth/residence", json=residence).status_code == 409
    membership = accepted(admin.request("GET", f"/properties/{property_id}/memberships"), 200)[0]
    review = f"/properties/{property_id}/memberships/{membership['id']}/review"
    assert (
        accepted(admin.request("PUT", review, json={"approved": True}), 200)["status"] == "approved"
    )
    assert accepted(browser.request("GET", "/auth/me"), 200)["memberships"] == [
        {"property_id": property_id, "status": "approved"}
    ]
