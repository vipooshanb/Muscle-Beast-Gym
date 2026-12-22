"""What the app needs before anyone can use it: the gym, its branches and its price list. Changes nothing later."""

from sqlalchemy.orm import Session

from app.core.security import hash_token, new_device_key
from app.models import Branch, Gym, Plan

BRANCHES = [
    ("Main Street", "129/1/1 Main Street, Matale"),
    ("VIP, Kings Street", "40 Kings Street, Matale"),
]
# The gym's new monthly prices, December 2026. The owner changes them in the admin portal.
PLANS = [
    ("Silver", 3000, 1, "Full gym floor, without treadmills"),
    ("Gold", 4500, 1, "Full gym floor, treadmills included"),
    ("Platinum", 6000, 1, "Personal trainer included"),
    ("Family", 12000, 4, "One plan for up to four people"),
]


def set_up(db: Session) -> None:
    if db.get(Gym, 1):
        return
    db.add(Gym(id=1, name="Muscle Beast Gym", phone="077 630 9651", email="musclebeastmatale@gmail.com"))
    for name, address in BRANCHES:
        db.add(Branch(name=name, address=address, device_key_hash=hash_token(new_device_key())))
        db.flush()
    for name, price, people, note in PLANS:
        db.add(Plan(name=name, months=1, price=price, people=people, note=note))
        db.flush()
    db.commit()
