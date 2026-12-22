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
    push,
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
    push,
    tickets,
    staff,
    settings,
    portal,
    push,
):
    api_router.include_router(module.router)
