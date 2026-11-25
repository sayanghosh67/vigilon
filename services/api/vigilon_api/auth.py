from datetime import UTC, datetime
from secrets import token_urlsafe
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import delete, func, select

from .models import (
    Apartment,
    AuthorityApplication,
    Building,
    Floor,
    LoginSession,
    Property,
    PropertyMembership,
    User,
)
from .schemas import (
    ApartmentRegistration,
    AuthorityRegistration,
    HouseRegistration,
    Login,
    RegistrationRequest,
)
from .security import (
    DB,
    PASSWORDS,
    SESSION_TTL,
    Auth,
    audit,
    client_key,
    commit,
    cookie_name,
    csrf_token,
    digest,
    flush,
    rate_limit,
    same_origin,
    secure_cookie,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", status_code=201)
def register(data: RegistrationRequest, request: Request, db: DB):
    same_origin(request)
    rate_limit(f"register:{client_key(request)}", 30)
    apartment = None
    property_id = None
    if isinstance(data, HouseRegistration):
        property_id = db.scalar(
            select(Property.id).where(
                Property.kind == "house",
                Property.identifier == data.property_identifier,
                func.lower(Property.address) == data.address.lower(),
            )
        )
    elif isinstance(data, ApartmentRegistration):
        matches = db.scalars(
            select(Apartment)
            .join(Floor, Apartment.floor_id == Floor.id)
            .join(Building, Floor.building_id == Building.id)
            .join(Property, Building.property_id == Property.id)
            .where(
                Property.kind == "apartment",
                func.lower(Property.address) == data.address.lower(),
                func.lower(Building.name) == data.building_name.lower(),
                func.lower(Floor.label) == data.floor.lower(),
                func.lower(Apartment.flat_number) == data.flat_number.lower(),
            )
            .limit(2)
        ).all()
        if len(matches) == 1:
            apartment = matches[0]
            property_id = apartment.property_id
    authority = isinstance(data, AuthorityRegistration)
    if not authority and property_id is None:
        raise HTTPException(422, "Residence could not be matched to a registered property")

    user = User(
        id=uuid4(),
        email=data.email.lower(),
        full_name=data.full_name,
        phone=data.phone,
        password_hash=PASSWORDS.hash(data.password),
        role="applicant" if authority else "resident",
    )
    db.add(user)
    flush(db)

    if authority:
        db.add(
            AuthorityApplication(
                user_id=user.id,
                department=data.department,
                official_id=data.official_id,
                jurisdiction=data.jurisdiction.lower(),
            )
        )
    else:
        db.add(
            PropertyMembership(
                user_id=user.id,
                property_id=property_id,
                apartment_id=apartment.id if apartment else None,
            )
        )
    audit(db, user, "registration.submitted", user.id)
    commit(db)
    return {"user_id": user.id, "status": "pending"}


@router.post("/login")
def login(data: Login, request: Request, response: Response, db: DB):
    same_origin(request)
    email = data.email.lower()
    rate_limit(f"login:ip:{client_key(request)}", 150)
    rate_limit(f"login:account:{email}", 10, 300)
    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(user, data.password) or user is None:
        raise HTTPException(401, "Invalid email or password")
    if PASSWORDS.check_needs_rehash(user.password_hash):
        user.password_hash = PASSWORDS.hash(data.password)
    raw = token_urlsafe(32)
    old = request.cookies.get(cookie_name())
    if old and len(old) <= 128:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(old)))
    db.add(
        LoginSession(
            user_id=user.id, token_hash=digest(raw), expires_at=datetime.now(UTC) + SESSION_TTL
        )
    )
    audit(db, user, "session.created", user.id)
    commit(db)
    response.set_cookie(
        cookie_name(),
        raw,
        max_age=int(SESSION_TTL.total_seconds()),
        secure=secure_cookie(),
        httponly=True,
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"user_id": user.id, "role": user.role, "csrf_token": csrf_token(raw)}


@router.get("/me")
def me(principal: Auth, db: DB):
    user = principal.user
    authority = db.scalar(
        select(AuthorityApplication.status).where(AuthorityApplication.user_id == user.id)
    )
    memberships = db.execute(
        select(PropertyMembership.property_id, PropertyMembership.status).where(
            PropertyMembership.user_id == user.id
        )
    ).all()
    return {
        "user_id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "authority_status": authority,
        "memberships": [
            {"property_id": row.property_id, "status": row.status} for row in memberships
        ],
        "csrf_token": csrf_token(principal.token),
    }


@router.post("/logout", status_code=204)
def logout(principal: Auth, db: DB):
    db.delete(principal.session)
    audit(db, principal.user, "session.revoked", principal.user.id)
    commit(db)
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(
        cookie_name(), path="/", secure=secure_cookie(), httponly=True, samesite="lax"
    )
    return response
