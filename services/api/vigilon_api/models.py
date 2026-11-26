from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Role(Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(32), primary_key=True)


class Permission(Base):
    __tablename__ = "permissions"
    name: Mapped[str] = mapped_column(String(40), primary_key=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role: Mapped[str] = mapped_column(ForeignKey("roles.name"), primary_key=True)
    permission: Mapped[str] = mapped_column(ForeignKey("permissions.name"), primary_key=True)


class User(Record, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(32))
    role: Mapped[str] = mapped_column(ForeignKey("roles.name"))
    active: Mapped[bool] = mapped_column(server_default=text("true"))
    residence_request: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    __table_args__ = (CheckConstraint("email = lower(email)", name="ck_users_email_lower"),)


class LoginSession(Record, Base):
    __tablename__ = "login_sessions"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Property(Record, Base):
    __tablename__ = "properties"
    identifier: Mapped[str] = mapped_column(String(64), unique=True)
    address: Mapped[str] = mapped_column(String(300))
    jurisdiction: Mapped[str] = mapped_column(String(100), index=True)
    kind: Mapped[str] = mapped_column(String(16))
    __table_args__ = (CheckConstraint("kind IN ('apartment', 'house')", name="ck_properties_kind"),)


class Building(Record, Base):
    __tablename__ = "buildings"
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"))
    name: Mapped[str] = mapped_column(String(100))
    __table_args__ = (
        UniqueConstraint("property_id", "name"),
        UniqueConstraint("id", "property_id"),
    )


class Floor(Record, Base):
    __tablename__ = "floors"
    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id"))
    property_id: Mapped[UUID]
    label: Mapped[str] = mapped_column(String(40))
    __table_args__ = (
        UniqueConstraint("building_id", "label"),
        UniqueConstraint("id", "property_id"),
        ForeignKeyConstraint(
            ["building_id", "property_id"], ["buildings.id", "buildings.property_id"]
        ),
    )


class Apartment(Record, Base):
    __tablename__ = "apartments"
    floor_id: Mapped[UUID]
    property_id: Mapped[UUID]
    flat_number: Mapped[str] = mapped_column(String(40))
    __table_args__ = (
        UniqueConstraint("floor_id", "flat_number"),
        UniqueConstraint("id", "property_id"),
        ForeignKeyConstraint(["floor_id", "property_id"], ["floors.id", "floors.property_id"]),
    )


class PropertyMembership(Record, Base):
    __tablename__ = "property_memberships"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"), index=True)
    apartment_id: Mapped[UUID | None]
    status: Mapped[str] = mapped_column(String(16), server_default="pending")
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    __table_args__ = (
        UniqueConstraint("user_id", "property_id"),
        ForeignKeyConstraint(
            ["apartment_id", "property_id"], ["apartments.id", "apartments.property_id"]
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')", name="ck_membership_status"
        ),
        CheckConstraint(
            "(status = 'pending') = (reviewed_by IS NULL)", name="ck_membership_review"
        ),
    )


class AuthorityApplication(Record, Base):
    __tablename__ = "authority_applications"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    department: Mapped[str] = mapped_column(String(100))
    official_id: Mapped[str] = mapped_column(String(100))
    jurisdiction: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(16), server_default="pending")
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    __table_args__ = (
        UniqueConstraint("department", "official_id"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')", name="ck_authority_status"
        ),
        CheckConstraint("(status = 'pending') = (reviewed_by IS NULL)", name="ck_authority_review"),
    )


class PropertyGrant(Base):
    __tablename__ = "property_grants"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"), primary_key=True)


class AuthorizedStream(Record, Base):
    __tablename__ = "authorized_streams"
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"))
    protocol: Mapped[str] = mapped_column(String(12))
    secret_ref: Mapped[str] = mapped_column(String(128))
    __table_args__ = (
        UniqueConstraint("property_id", "protocol", "secret_ref"),
        CheckConstraint("protocol IN ('rtsp', 'https', 'onvif')", name="ck_authorized_protocol"),
        CheckConstraint("secret_ref ~ '^[a-zA-Z0-9][a-zA-Z0-9_-]*$'", name="ck_authorized_ref"),
    )


class Camera(Record, Base):
    __tablename__ = "cameras"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    camera_type: Mapped[str] = mapped_column(String(24))
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"), index=True)
    floor_id: Mapped[UUID | None]
    location: Mapped[str] = mapped_column(String(200))
    zone: Mapped[str] = mapped_column(String(80))
    stream_protocol: Mapped[str] = mapped_column(String(12))
    stream_secret_ref: Mapped[str] = mapped_column(String(128))
    active: Mapped[bool] = mapped_column(server_default=text("true"))
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        ForeignKeyConstraint(
            ["property_id", "stream_protocol", "stream_secret_ref"],
            [
                "authorized_streams.property_id",
                "authorized_streams.protocol",
                "authorized_streams.secret_ref",
            ],
            name="fk_camera_authorized_stream",
        ),
        ForeignKeyConstraint(["floor_id", "property_id"], ["floors.id", "floors.property_id"]),
        CheckConstraint("code ~ '^[A-Z0-9][A-Z0-9_-]*$'", name="ck_camera_code"),
        CheckConstraint(
            "camera_type IN ('fixed', 'ptz', 'doorbell', 'other')", name="ck_camera_type"
        ),
        CheckConstraint("stream_protocol IN ('rtsp', 'https', 'onvif')", name="ck_stream_protocol"),
        CheckConstraint("stream_secret_ref ~ '^[a-zA-Z0-9][a-zA-Z0-9_-]*$'", name="ck_stream_ref"),
        CheckConstraint("retired_at IS NULL OR NOT active", name="ck_camera_retired"),
    )


class CameraInstallation(Record, Base):
    __tablename__ = "camera_installation_history"
    camera_id: Mapped[UUID] = mapped_column(ForeignKey("cameras.id"), index=True)
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"))
    floor_id: Mapped[UUID | None]
    location: Mapped[str] = mapped_column(String(200))
    zone: Mapped[str] = mapped_column(String(80))
    installed_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        ForeignKeyConstraint(["floor_id", "property_id"], ["floors.id", "floors.property_id"]),
        Index(
            "uq_open_camera_installation",
            "camera_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )


# Existing Phase 0 table. Alembic preserves its deployed definition.
class ModelVersion(Record, Base):
    __tablename__ = "model_versions"
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    model_key: Mapped[str]
    version: Mapped[str]
    artifact_uri: Mapped[str]
    artifact_sha256: Mapped[str]


class DetectionEvent(Record, Base):
    __tablename__ = "detection_events"
    camera_id: Mapped[UUID] = mapped_column(ForeignKey("cameras.id"), index=True)
    model_version_id: Mapped[UUID | None] = mapped_column(ForeignKey("model_versions.id"))
    label: Mapped[str] = mapped_column(String(80))
    confidence: Mapped[float | None]
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    __table_args__ = (
        CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_detection_confidence"),
    )


class IncidentCandidate(Record, Base):
    __tablename__ = "incident_candidates"
    detection_event_id: Mapped[UUID] = mapped_column(ForeignKey("detection_events.id"), unique=True)


class Incident(Record, Base):
    __tablename__ = "incidents"
    candidate_id: Mapped[UUID] = mapped_column(ForeignKey("incident_candidates.id"), unique=True)
    status: Mapped[str] = mapped_column(String(24), server_default="open")
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'closed', 'notification_pending', "
            "'notified', 'acknowledged', 'resolved')",
            name="ck_incident_status",
        ),
    )


class Notification(Record, Base):
    __tablename__ = "notifications"
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EvidenceBlob(Base):
    __tablename__ = "evidence_blobs"
    sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[bytes] = mapped_column(LargeBinary)
    size_bytes: Mapped[int]
    __table_args__ = (
        CheckConstraint("sha256 ~ '^[a-f0-9]{64}$'", name="ck_evidence_blobs_sha"),
        CheckConstraint(
            "size_bytes BETWEEN 1 AND 16777216 AND size_bytes = octet_length(payload)",
            name="ck_evidence_blobs_size",
        ),
    )


class CandidateEvidence(Base):
    __tablename__ = "candidate_evidence"
    candidate_id: Mapped[UUID] = mapped_column(
        ForeignKey("incident_candidates.id", ondelete="CASCADE"), primary_key=True
    )
    sha256: Mapped[str] = mapped_column(ForeignKey("evidence_blobs.sha256"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (Index("ix_candidate_evidence_created_at", "created_at", "candidate_id"),)


class Evidence(Record, Base):
    __tablename__ = "evidence"
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    artifact_uri: Mapped[str] = mapped_column(String(500))
    sha256: Mapped[str] = mapped_column(String(64))
    __table_args__ = (CheckConstraint("sha256 ~ '^[a-f0-9]{64}$'", name="ck_evidence_sha"),)


class ReviewDecision(Record, Base):
    __tablename__ = "review_decisions"
    candidate_id: Mapped[UUID] = mapped_column(ForeignKey("incident_candidates.id"), index=True)
    reviewer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    decision: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(String(500))
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approve', 'reject', 'inconclusive')", name="ck_review_decision"
        ),
    )


class DispatchRecord(Record, Base):
    __tablename__ = "dispatch_records"
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    dispatcher_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    department: Mapped[str] = mapped_column(String(100))
    reference: Mapped[str] = mapped_column(String(100))


class AuditLog(Record, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(64))
    target_id: Mapped[UUID]


class CandidateContext(Base):
    __tablename__ = "candidate_context"
    candidate_id: Mapped[UUID] = mapped_column(
        ForeignKey("incident_candidates.id"), primary_key=True
    )
    property_id: Mapped[UUID] = mapped_column(ForeignKey("properties.id"), index=True)
    floor_id: Mapped[UUID | None] = mapped_column(ForeignKey("floors.id"))
    camera_code: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(String(300))
    location: Mapped[str] = mapped_column(String(200))
    jurisdiction: Mapped[str] = mapped_column(String(100))
    media_sha256: Mapped[str] = mapped_column(String(64))
    frame_offset: Mapped[float]
    dedupe_key: Mapped[str] = mapped_column(String(64), unique=True)
