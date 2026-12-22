from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints


def _not_blank(v: str) -> str:
    if not v:
        raise ValueError("must not be blank")
    return v


def text(limit: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=limit), AfterValidator(_not_blank)]


Name = text(120)
ShortName = text(80)
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Password = Annotated[str, Field(min_length=8, max_length=200)]
Email = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
]
Utc = Annotated[datetime, PlainSerializer(lambda d: d.isoformat() + "Z", return_type=str)]
PayMethod = Literal["cash", "card", "bank"]
Role = Literal["owner", "reception"]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Ok(BaseModel):
    ok: bool = True


class Created(BaseModel):
    id: int


class Page[T](BaseModel):
    total: int
    items: list[T]
