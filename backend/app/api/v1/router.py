from fastapi import APIRouter

from .endpoints import (
    auth,
    billing,
    business,
    door,
    members,
    payments,
    portal,
    programs,
    settings,
    site,
    staff,
    tickets,
)

api_router = APIRouter()
for module in (
    site,
    auth,
    business,
    members,
    billing,
    payments,
    door,
    programs,
    tickets,
    staff,
    settings,
    portal,
):
    api_router.include_router(module.router)
