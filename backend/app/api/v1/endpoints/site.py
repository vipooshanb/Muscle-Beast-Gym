"""What the public website shows from the database."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, TheGym
from app.models import Branch, Plan
from app.schemas.site import SiteOut

router = APIRouter(tags=["website"])


@router.get("/site")
def read_site(gym: TheGym, db: DB) -> SiteOut:
    plans = db.scalars(select(Plan).where(Plan.active, Plan.public).order_by(Plan.price))
    branches = db.scalars(select(Branch).order_by(Branch.id))
    return SiteOut(name=gym.name, phone=gym.phone, email=gym.email, branches=branches.all(), plans=plans.all())
