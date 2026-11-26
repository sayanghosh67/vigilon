from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Identifier = Annotated[
    str, StringConstraints(min_length=3, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 ()-]{5,30}$")
]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
CameraCode = Annotated[
    str, StringConstraints(min_length=3, max_length=64, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
]
CameraType = Literal["fixed", "ptz", "doorbell", "other"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: EmailStr = Field(max_length=254)
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class ProfileUpdate(Input):
    full_name: Name
    phone: Phone | None = None


class Signup(Login):
    password: Password
    full_name: Name


class PublicRegistration(Signup):
    kind: Literal["public"]


class Registration(Signup):
    phone: Phone


class HouseResidence(Input):
    kind: Literal["house"]
    property_identifier: Identifier
    address: Address


class ApartmentResidence(Input):
    kind: Literal["apartment"]
    building_name: Name
    address: Address
    floor: Label
    flat_number: Label


ResidenceRequest = Annotated[HouseResidence | ApartmentResidence, Field(discriminator="kind")]


class HouseRegistration(Registration, HouseResidence):
    pass


class ApartmentRegistration(Registration, ApartmentResidence):
    pass


class AuthorityRegistration(Registration):
    kind: Literal["authority"]
    department: Name
    official_id: Name
    jurisdiction: Name


RegistrationRequest = Annotated[
    PublicRegistration | HouseRegistration | ApartmentRegistration | AuthorityRegistration,
    Field(discriminator="kind"),
]


class PropertyCreate(Input):
    identifier: Identifier
    address: Address
    jurisdiction: Name
    kind: Literal["house", "apartment"]


class BuildingCreate(Input):
    name: Name


class FloorCreate(Input):
    label: Label


class ApartmentCreate(Input):
    flat_number: Label


class Review(Input):
    approved: bool


class Grant(Input):
    role: Literal["manager", "operator"]


class GrantByEmail(Grant):
    email: EmailStr = Field(max_length=254)


class Stream(Input):
    protocol: Literal["rtsp", "https", "onvif"]
    secret_ref: Annotated[
        str, StringConstraints(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    ]


class CameraCreate(Input):
    code: CameraCode
    camera_type: CameraType
    property_id: UUID
    floor_id: UUID | None = None
    location: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    zone: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    stream: Stream
    active: bool = True


class CameraPatch(Input):
    code: CameraCode | None = None
    camera_type: CameraType | None = None
    property_id: UUID | None = None
    floor_id: UUID | None = None
    location: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
        | None
    ) = None
    zone: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None
    ) = None
    stream: Stream | None = None
    active: bool | None = None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field")
        for field in self.model_fields_set - {"floor_id"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class CameraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    code: CameraCode
    camera_type: CameraType
    property_id: UUID
    floor_id: UUID | None
    location: str
    zone: str
    stream_protocol: Literal["rtsp", "https", "onvif"]
    active: bool
    created_at: datetime


class CameraPage(BaseModel):
    items: list[CameraResponse]
    total: int
    limit: int
    offset: int
