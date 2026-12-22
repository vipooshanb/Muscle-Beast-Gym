"""Column pieces that many tables share."""

from typing import Annotated

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import mapped_column

PK = Annotated[int, mapped_column(primary_key=True)]
Moment = DATETIME(fsp=6)  # plain DATETIME rounds to whole seconds

BranchFK = Annotated[int, mapped_column(ForeignKey("branches.id"), index=True)]
MemberFK = Annotated[int, mapped_column(ForeignKey("members.id"), index=True)]
PlanFK = Annotated[int, mapped_column(ForeignKey("plans.id"), index=True)]
