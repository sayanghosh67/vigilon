from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import or_, select

from .auth import match_residence
from .models import (
    Apartment,
    AuthorityApplication,
    AuthorizedStream,
    Building,
    Floor,
    Property,
    PropertyGrant,
    PropertyMembership,
    User,
)
from .schemas import (
    ApartmentCreate,
    BuildingCreate,
    FloorCreate,
    Grant,
    GrantByEmail,
    PropertyCreate,
    Review,
    Stream,
)
from .security import DB, Auth, audit, commit, require

router = APIRouter(tags=["administration"])


def save(db, principal, record, action):
    record.id = uuid4()
    db.add(record)
    audit(db, principal.user, action, record.id)
    commit(db)
    return {"id": record.id}


@router.get("/users")
def list_users(
    principal: Auth,
    db: DB,
    search: str = Query("", max_length=100),
    role: str | None = Query(None, max_length=32),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    require(db, principal, "administration")
    query = select(User)
    if search:
        query = query.where(
            or_(
                User.email.icontains(search, autoescape=True),
                User.full_name.icontains(search, autoescape=True),
            )
        )
    if role:
        query = query.where(User.role == role)
    rows = db.scalars(query.order_by(User.email, User.id).offset(offset).limit(limit))
    return [
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "active": user.active,
        }
        for user in rows
    ]


@router.get("/residence-requests")
def list_residence_requests(
    principal: Auth, db: DB, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
):
    require(db, principal, "administration")
    users = db.scalars(
        select(User)
        .where(User.residence_request.is_not(None))
        .order_by(User.created_at, User.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {"user_id": user.id, "full_name": user.full_name, "residence": user.residence_request}
        for user in users
    ]


@router.post("/residence-requests/{user_id}/match")
def match_residence_request(user_id: UUID, principal: Auth, db: DB):
    require(db, principal, "administration")
    user = db.get(User, user_id, with_for_update=True)
    if user is None or user.residence_request is None:
        raise HTTPException(404, "Pending residence request not found")
    property_id, apartment = match_residence(db, user.residence_request)
    if property_id is None:
        raise HTTPException(409, "Residence is not in the property inventory")
    user.residence_request = None
    return save(
        db,
        principal,
        PropertyMembership(
            user_id=user_id,
            property_id=property_id,
            apartment_id=apartment.id if apartment else None,
        ),
        "membership.matched",
    )


@router.post("/properties", status_code=201)
def add_property(data: PropertyCreate, principal: Auth, db: DB):
    require(db, principal, "administration")
    return save(
        db,
        principal,
        Property(**(data.model_dump() | {"jurisdiction": data.jurisdiction.lower()})),
        "property.created",
    )


@router.get("/properties")
def list_properties(
    principal: Auth, db: DB, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
):
    properties = select(Property)
    if principal.user.role == "manager":
        require(db, principal, "membership.review")
        properties = properties.join(PropertyGrant).where(
            PropertyGrant.user_id == principal.user.id
        )
    else:
        require(db, principal, "administration")
    rows = db.scalars(properties.order_by(Property.identifier).offset(offset).limit(limit))
    return [
        {
            "id": row.id,
            "identifier": row.identifier,
            "address": row.address,
            "kind": row.kind,
            "jurisdiction": row.jurisdiction,
        }
        for row in rows
    ]


@router.get("/properties/{property_id}/inventory")
def property_inventory(property_id: UUID, principal: Auth, db: DB):
    require(db, principal, "administration")
    property_ = db.get(Property, property_id)
    if property_ is None:
        raise HTTPException(404, "Property not found")
    buildings = db.scalars(
        select(Building).where(Building.property_id == property_id).order_by(Building.name)
    ).all()
    floors = db.scalars(
        select(Floor).where(Floor.property_id == property_id).order_by(Floor.label)
    ).all()
    apartments = db.scalars(
        select(Apartment)
        .where(Apartment.property_id == property_id)
        .order_by(Apartment.flat_number)
    ).all()
    return {
        "property": {
            "id": property_.id,
            "identifier": property_.identifier,
            "kind": property_.kind,
        },
        "buildings": [{"id": building.id, "name": building.name} for building in buildings],
        "floors": [
            {"id": floor.id, "building_id": floor.building_id, "label": floor.label}
            for floor in floors
        ],
        "apartments": [
            {"id": flat.id, "floor_id": flat.floor_id, "flat_number": flat.flat_number}
            for flat in apartments
        ],
    }


@router.post("/properties/{property_id}/buildings", status_code=201)
def add_building(property_id: UUID, data: BuildingCreate, principal: Auth, db: DB):
    require(db, principal, "administration")
    property_ = db.get(Property, property_id)
    if not property_ or property_.kind != "apartment":
        raise HTTPException(404, "Apartment property not found")
    return save(
        db, principal, Building(property_id=property_id, name=data.name.lower()), "building.created"
    )


@router.post("/buildings/{building_id}/floors", status_code=201)
def add_floor(building_id: UUID, data: FloorCreate, principal: Auth, db: DB):
    require(db, principal, "administration")
    building = db.get(Building, building_id)
    if building is None:
        raise HTTPException(404, "Building not found")
    return save(
        db,
        principal,
        Floor(building_id=building_id, property_id=building.property_id, label=data.label.lower()),
        "floor.created",
    )


@router.post("/floors/{floor_id}/apartments", status_code=201)
def add_apartment(floor_id: UUID, data: ApartmentCreate, principal: Auth, db: DB):
    require(db, principal, "administration")
    floor = db.get(Floor, floor_id)
    if floor is None:
        raise HTTPException(404, "Floor not found")
    return save(
        db,
        principal,
        Apartment(
            floor_id=floor_id, property_id=floor.property_id, flat_number=data.flat_number.lower()
        ),
        "apartment.created",
    )


@router.get("/authority-applications")
def authority_queue(
    principal: Auth, db: DB, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
):
    require(db, principal, "administration")
    rows = db.scalars(
        select(AuthorityApplication)
        .where(AuthorityApplication.status == "pending")
        .order_by(AuthorityApplication.created_at, AuthorityApplication.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "department": row.department,
            "official_id": row.official_id,
            "jurisdiction": row.jurisdiction,
            "status": row.status,
        }
        for row in rows
    ]


@router.put("/authority-applications/{application_id}/review")
def review_authority(application_id: UUID, decision: Review, principal: Auth, db: DB):
    require(db, principal, "administration")
    application = db.get(AuthorityApplication, application_id, with_for_update=True)
    if application is None:
        raise HTTPException(404, "Application not found")
    user = db.get(User, application.user_id, with_for_update=True)
    if application.status != "pending" or user.role != "applicant":
        raise HTTPException(409, "Application is no longer pending")
    application.status = "approved" if decision.approved else "rejected"
    application.reviewed_by = principal.user.id
    if decision.approved:
        user.role = "authority"
    audit(db, principal.user, f"authority.{application.status}", application.id)
    commit(db)
    return {"status": application.status}


def review_scope(db, principal, property_id):
    require(db, principal, "membership.review")
    if (
        principal.user.role != "admin"
        and db.get(PropertyGrant, (principal.user.id, property_id)) is None
    ):
        raise HTTPException(404, "Property not found")


@router.get("/properties/{property_id}/memberships")
def memberships(
    property_id: UUID,
    principal: Auth,
    db: DB,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    review_scope(db, principal, property_id)
    if db.get(Property, property_id) is None:
        raise HTTPException(404, "Property not found")
    rows = db.execute(
        select(PropertyMembership, User)
        .join(User, User.id == PropertyMembership.user_id)
        .where(
            PropertyMembership.property_id == property_id, PropertyMembership.status == "pending"
        )
        .order_by(PropertyMembership.created_at, PropertyMembership.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "apartment_id": row.apartment_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "status": row.status,
        }
        for row, user in rows
    ]


@router.put("/properties/{property_id}/memberships/{membership_id}/review")
def review_membership(
    property_id: UUID, membership_id: UUID, decision: Review, principal: Auth, db: DB
):
    review_scope(db, principal, property_id)
    member = db.scalar(
        select(PropertyMembership)
        .where(
            PropertyMembership.id == membership_id, PropertyMembership.property_id == property_id
        )
        .with_for_update()
    )
    if member is None:
        raise HTTPException(404, "Membership not found")
    if member.user_id == principal.user.id:
        raise HTTPException(403, "Self-review is prohibited")
    if member.status != "pending":
        raise HTTPException(409, "Membership is no longer pending")
    member.status = "approved" if decision.approved else "rejected"
    member.reviewed_by = principal.user.id
    audit(db, principal.user, f"membership.{member.status}", member.id)
    commit(db)
    return {"status": member.status}


@router.get("/properties/{property_id}/grants")
def list_property_grants(
    property_id: UUID,
    principal: Auth,
    db: DB,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    require(db, principal, "administration")
    if db.get(Property, property_id) is None:
        raise HTTPException(404, "Property not found")
    users = db.scalars(
        select(User)
        .join(PropertyGrant)
        .where(PropertyGrant.property_id == property_id)
        .order_by(User.email)
        .offset(offset)
        .limit(limit)
    )
    return [
        {"user_id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role}
        for user in users
    ]


@router.post("/properties/{property_id}/grants")
def grant_property_by_email(property_id: UUID, data: GrantByEmail, principal: Auth, db: DB):
    require(db, principal, "administration")
    user_id = db.scalar(select(User.id).where(User.email == data.email.lower()))
    if user_id is None:
        raise HTTPException(404, "User or property not found")
    return grant_property(property_id, user_id, data, principal, db)


@router.put("/properties/{property_id}/grants/{user_id}")
def grant_property(property_id: UUID, user_id: UUID, data: Grant, principal: Auth, db: DB):
    require(db, principal, "administration")
    user = db.get(User, user_id, with_for_update=True)
    if user is None or db.get(Property, property_id) is None:
        raise HTTPException(404, "User or property not found")
    if user.role not in {"resident", data.role}:
        raise HTTPException(409, "User is ineligible for this role")
    user.role = data.role
    if db.get(PropertyGrant, (user_id, property_id)) is None:
        db.add(PropertyGrant(user_id=user_id, property_id=property_id))
        audit(db, principal.user, f"grant.{data.role}", user_id)
    commit(db)
    return {"role": user.role, "property_id": property_id}


@router.delete("/properties/{property_id}/grants/{user_id}", status_code=204)
def revoke_property(property_id: UUID, user_id: UUID, principal: Auth, db: DB):
    require(db, principal, "administration")
    db.get(User, user_id, with_for_update=True)
    grant = db.get(PropertyGrant, (user_id, property_id))
    if grant is None:
        raise HTTPException(404, "Grant not found")
    db.delete(grant)
    audit(db, principal.user, "grant.revoked", user_id)
    commit(db)


@router.post("/properties/{property_id}/authorized-streams", status_code=201)
def authorize_stream(property_id: UUID, data: Stream, principal: Auth, db: DB):
    require(db, principal, "administration")
    if db.get(Property, property_id) is None:
        raise HTTPException(404, "Property not found")
    stream = AuthorizedStream(property_id=property_id, **data.model_dump())
    return save(db, principal, stream, "stream.authorized")


@router.get("/properties/{property_id}/authorized-streams")
def list_authorized_streams(
    property_id: UUID,
    principal: Auth,
    db: DB,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    require(db, principal, "camera.write")
    review_scope(db, principal, property_id)
    if db.get(Property, property_id) is None:
        raise HTTPException(404, "Property not found")
    rows = db.scalars(
        select(AuthorizedStream)
        .where(AuthorizedStream.property_id == property_id)
        .order_by(AuthorizedStream.created_at, AuthorizedStream.id)
        .offset(offset)
        .limit(limit)
    )
    return [{"id": row.id, "protocol": row.protocol, "secret_ref": row.secret_ref} for row in rows]
