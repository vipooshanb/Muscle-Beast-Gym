from sqlalchemy import select
from sqlalchemy.orm import Session


def lock(db: Session, model, id: int):
    """Wait until nobody else is changing this row, then read it fresh.

    Always lock the member before the gym row, so two requests cannot block each other.
    """
    return db.scalar(select(model).where(model.id == id).with_for_update().execution_options(populate_existing=True))
