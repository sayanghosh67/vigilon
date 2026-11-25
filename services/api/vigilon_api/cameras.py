from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select, update

from .models import (
    AuthorityApplication,
    AuthorizedStream,
    Camera,
    CameraInstallation,
    Floor,
    Property,
    PropertyGrant,
)
from .schemas import CameraCreate, CameraPage, CameraPatch, CameraResponse, CameraType
from .security import DB, Auth, audit, commit, flush, require

router = APIRouter(prefix="/cameras", tags=["cameras"])


def property_scope(principal):
    user = principal.user
    if user.role == "admin":
        return select(Property.id)
    if user.role == "authority":
        return select(Property.id).where(
            Property.jurisdiction.in_(
                select(AuthorityApplication.jurisdiction).where(
                    AuthorityApplication.user_id == user.id,
                    AuthorityApplication.status == "approved",
                )
            )
        )
    return select(PropertyGrant.property_id).where(PropertyGrant.user_id == user.id)


def get_camera(db, principal, camera_id, write=False):
    require(db, principal, "camera.write" if write else "camera.read")
    query = select(Camera).where(
        Camera.id == camera_id,
        Camera.retired_at.is_(None),
        Camera.property_id.in_(property_scope(principal)),
    )
    camera = db.scalar(query.with_for_update() if write else query)
    if camera is None:
        raise HTTPException(404, "Camera not found")
    return camera


def validate_placement(db, principal, property_id, floor_id):
    property_ = db.scalar(
        select(Property).where(
            Property.id == property_id, Property.id.in_(property_scope(principal))
        )
    )
    if property_ is None:
        raise HTTPException(404, "Property not found")
    if floor_id is None:
        if property_.kind == "apartment":
            raise HTTPException(422, "Floor is required for an apartment property")
        return
    floor = db.get(Floor, floor_id)
    if property_.kind != "apartment" or floor is None or floor.property_id != property_id:
        raise HTTPException(422, "Floor does not belong to the property")


def validate_stream(db, property_id, protocol, reference):
    found = db.scalar(
        select(AuthorizedStream.id).where(
            AuthorizedStream.property_id == property_id,
            AuthorizedStream.protocol == protocol,
            AuthorizedStream.secret_ref == reference,
        )
    )
    if found is None:
        raise HTTPException(422, "Stream is not authorized for this property")


def open_installation(db, principal, camera):
    db.add(
        CameraInstallation(
            camera_id=camera.id,
            property_id=camera.property_id,
            floor_id=camera.floor_id,
            location=camera.location,
            zone=camera.zone,
            installed_by=principal.user.id,
        )
    )


def close_installation(db, camera):
    db.execute(
        update(CameraInstallation)
        .where(CameraInstallation.camera_id == camera.id, CameraInstallation.ended_at.is_(None))
        .values(ended_at=datetime.now(UTC))
    )


@router.post("", status_code=201, response_model=CameraResponse)
def create_camera(data: CameraCreate, principal: Auth, db: DB):
    require(db, principal, "camera.write")
    validate_placement(db, principal, data.property_id, data.floor_id)
    validate_stream(db, data.property_id, data.stream.protocol, data.stream.secret_ref)
    camera = Camera(
        id=uuid4(),
        **data.model_dump(exclude={"stream"}),
        stream_protocol=data.stream.protocol,
        stream_secret_ref=data.stream.secret_ref,
    )
    db.add(camera)
    flush(db)
    open_installation(db, principal, camera)
    audit(db, principal.user, "camera.created", camera.id)
    commit(db)
    return camera


@router.get("", response_model=CameraPage)
def list_cameras(
    principal: Auth,
    db: DB,
    property_id: UUID | None = None,
    floor_id: UUID | None = None,
    active: bool | None = None,
    camera_type: CameraType | None = None,
    zone: str | None = Query(None, max_length=80),
    search: str | None = Query(None, min_length=1, max_length=100),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100_000),
):
    require(db, principal, "camera.read")
    filters = [Camera.retired_at.is_(None), Camera.property_id.in_(property_scope(principal))]
    for column, value in (
        (Camera.property_id, property_id),
        (Camera.floor_id, floor_id),
        (Camera.active, active),
        (Camera.camera_type, camera_type),
        (Camera.zone, zone),
    ):
        if value is not None:
            filters.append(column == value)
    if search:
        filters.append(
            or_(
                *(
                    column.icontains(search, autoescape=True)
                    for column in (Camera.code, Camera.location, Camera.zone)
                )
            )
        )
    total = db.scalar(select(func.count()).select_from(Camera).where(*filters))
    rows = db.scalars(
        select(Camera).where(*filters).order_by(Camera.code, Camera.id).offset(offset).limit(limit)
    )
    return {
        "items": list(rows),
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{camera_id}", response_model=CameraResponse)
def read_camera(camera_id: UUID, principal: Auth, db: DB):
    return get_camera(db, principal, camera_id)


@router.get("/{camera_id}/installations")
def list_installations(
    camera_id: UUID,
    principal: Auth,
    db: DB,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    require(db, principal, "camera.read")
    history = select(CameraInstallation).where(
        CameraInstallation.camera_id == camera_id,
        CameraInstallation.property_id.in_(property_scope(principal)),
    )
    if not db.scalar(select(history.exists())):
        raise HTTPException(404, "Installation history not found")
    rows = db.scalars(
        history.order_by(CameraInstallation.created_at.desc(), CameraInstallation.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            key: getattr(row, key)
            for key in (
                "id",
                "property_id",
                "floor_id",
                "location",
                "zone",
                "created_at",
                "ended_at",
            )
        }
        for row in rows
    ]


@router.patch("/{camera_id}", response_model=CameraResponse)
def update_camera(camera_id: UUID, data: CameraPatch, principal: Auth, db: DB):
    camera = get_camera(db, principal, camera_id, write=True)
    fields = data.model_dump(exclude_unset=True, exclude={"stream"})
    destination = fields.get("property_id", camera.property_id)
    placement = ("property_id", "floor_id", "location", "zone")
    placement_changed = any(
        key in fields and fields[key] != getattr(camera, key) for key in placement
    )
    if placement_changed:
        validate_placement(
            db,
            principal,
            fields.get("property_id", camera.property_id),
            fields.get("floor_id", camera.floor_id),
        )
    if data.stream or "property_id" in data.model_fields_set:
        validate_stream(
            db,
            destination,
            data.stream.protocol if data.stream else camera.stream_protocol,
            data.stream.secret_ref if data.stream else camera.stream_secret_ref,
        )
    if placement_changed:
        close_installation(db, camera)
        for key in placement:
            if key in fields:
                setattr(camera, key, fields.pop(key))
        open_installation(db, principal, camera)
    for key, value in fields.items():
        setattr(camera, key, value)
    if data.stream:
        camera.stream_protocol = data.stream.protocol
        camera.stream_secret_ref = data.stream.secret_ref
    audit(db, principal.user, "camera.updated", camera.id)
    commit(db)
    return camera


@router.delete("/{camera_id}", status_code=204)
def retire_camera(camera_id: UUID, principal: Auth, db: DB):
    camera = get_camera(db, principal, camera_id, write=True)
    close_installation(db, camera)
    camera.active = False
    camera.retired_at = datetime.now(UTC)
    audit(db, principal.user, "camera.retired", camera.id)
    commit(db)
