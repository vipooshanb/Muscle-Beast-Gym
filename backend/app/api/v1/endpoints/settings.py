"""The gym's details, the on/off switches, and the branches. Only the owner."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import Owner
from app.core.security import hash_token, new_device_key
from app.data.features import FEATURES, Portal
from app.models import AuditLog, Branch
from app.schemas.common import Ok
from app.schemas.settings import BranchIn, DeviceKeyOut, FeatureIn, FeatureOut, SettingsIn, SettingsOut
from app.services import features

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
def read_settings(ctx: Owner) -> SettingsOut:
    log = ctx.db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(20))
    on: dict[Portal, set[str]] = {portal: features.turned_on(ctx.db, portal) for portal in FEATURES}
    return SettingsOut(
        **{field: getattr(ctx.gym, field) for field in SettingsIn.model_fields},
        branches=ctx.db.scalars(select(Branch).order_by(Branch.id)).all(),
        features={
            portal: [FeatureOut(key=f.key, label=f.label, help=f.help, on=f.key in on[portal]) for f in list_]
            for portal, list_ in FEATURES.items()
        },
        log=log.all(),
    )


@router.put("")
def update_settings(body: SettingsIn, ctx: Owner) -> Ok:
    for field, value in body.model_dump().items():
        setattr(ctx.gym, field, value)
    ctx.log("Changed the gym settings")
    ctx.db.commit()
    return Ok()


@router.put("/features")
def turn_feature(body: FeatureIn, ctx: Owner) -> Ok:
    """Turns one part of the reception or member portal on or off. It works from the next request."""
    label = features.turn(ctx.db, body.portal, body.key, body.on)
    ctx.log(
        f"Turned {'on' if body.on else 'off'} “{label}” for {'reception' if body.portal == 'reception' else 'members'}"
    )
    ctx.db.commit()
    return Ok()


@router.put("/branches/{id}")
def update_branch(id: int, body: BranchIn, ctx: Owner) -> Ok:
    branch = ctx.get(Branch, id)
    branch.name, branch.address = body.name, body.address
    ctx.log(f"Changed the branch {branch.name}")
    ctx.db.commit()
    return Ok()


@router.post("/branches/{id}/device-key")
def new_door_key(id: int, ctx: Owner) -> DeviceKeyOut:
    """For the scanner or fingerprint reader at the door. The old key stops working. Shown only once."""
    branch, key = ctx.get(Branch, id), new_device_key()
    branch.device_key_hash = hash_token(key)
    ctx.log(f"Made a new door key for {branch.name}")
    ctx.db.commit()
    return DeviceKeyOut(device_key=key)
