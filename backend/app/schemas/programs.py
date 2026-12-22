from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from .common import Name, text

Kind = Literal["workout", "meal"]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)]


class Item(BaseModel):
    id: str = Field("", max_length=12, pattern=r"^[0-9a-f]*$")
    name: Name
    sets: int | None = Field(None, ge=1, le=20)
    reps: Short = ""
    rest: int | None = Field(None, ge=0, le=900)  # seconds
    meal: Short = ""
    kcal: int | None = Field(None, ge=0, le=5000)


class Day(BaseModel):
    name: text(40)
    items: list[Item] = Field(min_length=1, max_length=30)


class ReadyProgram(BaseModel):
    kind: Kind
    name: text(80)
    note: Note = ""
    days: list[Day] = Field(min_length=1, max_length=14)


class ProgramIn(ReadyProgram):
    @model_validator(mode="after")
    def _right_fields(self):
        for day in self.days:
            for item in day.items:
                if self.kind == "workout" and not (item.sets and item.reps):
                    raise ValueError("every exercise needs sets and reps")
                if self.kind == "meal" and not item.meal:
                    raise ValueError("every food needs a meal")
        return self


class ProgramOut(ReadyProgram):
    id: int
    followers: int


class Follower(BaseModel):
    assignment_id: int
    member_id: int
    member: str
    starts_on: date
    given_by: str
    active_days: int  # of the last 7
    last_tick: date | None


class ProgramDetail(ProgramOut):
    members: list[Follower]


class GiveIn(BaseModel):
    member_id: int


class MyProgram(ReadyProgram):
    assignment_id: int
    given_by: str
    today: int
    done: list[str]


class TickIn(BaseModel):
    assignment_id: int
    item_id: str = Field(max_length=12)
    done: bool
