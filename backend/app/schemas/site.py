from pydantic import BaseModel

from .common import Out


class PlanPublic(Out):
    id: int
    name: str
    months: int
    price: int
    people: int
    note: str


class BranchOut(Out):
    id: int
    name: str
    address: str


class SiteOut(BaseModel):
    name: str
    phone: str
    email: str
    branches: list[BranchOut]
    plans: list[PlanPublic]
