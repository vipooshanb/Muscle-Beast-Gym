"""Cleans phone numbers."""

import re


def phone_or_none(raw: str) -> str | None:
    """077 630 9651, +94 77 630 9651 and 776309651 are the same phone."""
    digits = re.sub(r"[^0-9]", "", raw)
    digits = re.sub(r"^(0094|94)(?=\d{9}$)", "0", digits)
    if re.fullmatch(r"[1-9]\d{8}", digits):  # Excel drops the first zero
        digits = "0" + digits
    return digits if re.fullmatch(r"0\d{9}", digits) else None
