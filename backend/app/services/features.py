"""Which parts of the reception and member portals are on."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Invalid
from app.data.features import FEATURES, Portal
from app.models import FeatureSwitch


def turned_on(db: Session, portal: Portal) -> set[str]:
    query = select(FeatureSwitch.feature, FeatureSwitch.enabled).where(FeatureSwitch.portal == portal)
    changed = dict(db.execute(query).all())
    return {f.key for f in FEATURES[portal] if changed.get(f.key, f.on)}


def turn(db: Session, portal: Portal, key: str, on: bool) -> str:
    """Saves the switch and returns its label."""
    feature = next((f for f in FEATURES[portal] if f.key == key), None)
    if not feature:
        raise Invalid("There is no such switch.")
    db.merge(FeatureSwitch(portal=portal, feature=key, enabled=on))
    return feature.label
