"""Workout plans and meal plans."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import Staff, StaffContext
from app.core.errors import NotFound
from app.core.time import today
from app.data.ready_programs import READY
from app.models import Assignment, Member, Program
from app.schemas.common import Created, Ok
from app.schemas.programs import Follower, GiveIn, Kind, ProgramDetail, ProgramIn, ProgramOut, ReadyProgram
from app.services import programs

router = APIRouter(tags=["workouts and meals"])


SWITCH = {"workout": "workouts", "meal": "meals"}  # kind of plan -> its switch


def _program(ctx: StaffContext, id: int) -> Program:
    program = ctx.get(Program, id)
    ctx.need(SWITCH[program.kind])
    if program.archived:
        raise NotFound("This plan was deleted.")
    return program


def _fields(p: Program) -> dict:
    return {"id": p.id, "kind": p.kind, "name": p.name, "note": p.note, "days": p.days}


@router.get("/programs/ready")
def ready_programs(kind: Kind, ctx: Staff) -> list[ReadyProgram]:
    ctx.need(SWITCH[kind])
    return [p for p in READY if p["kind"] == kind]


@router.get("/programs")
def list_programs(kind: Kind, ctx: Staff) -> list[ProgramOut]:
    ctx.need(SWITCH[kind])
    counts = programs.followers(ctx.db, ctx.gym)
    rows = ctx.db.scalars(select(Program).where(Program.kind == kind, ~Program.archived).order_by(Program.name))
    return [ProgramOut(**_fields(p), followers=counts.get(p.id, 0)) for p in rows]


@router.post("/programs", status_code=201)
def create_program(body: ProgramIn, ctx: Staff) -> Created:
    ctx.need(SWITCH[body.kind])
    values = body.model_dump()
    program = Program(**{**values, "days": programs.with_ids(values["days"])})
    ctx.db.add(program)
    ctx.db.flush()
    ctx.log(f"Added the {body.kind} plan {body.name}")
    ctx.db.commit()
    return Created(id=program.id)


@router.get("/programs/{id}")
def read_program(id: int, ctx: Staff) -> ProgramDetail:
    program = _program(ctx, id)
    rows = ctx.db.scalars(
        select(Assignment)
        .join(Member, Assignment.member_id == Member.id)
        .where(Assignment.program_id == id, Assignment.live.is_(True))
        .order_by(Member.name)
    ).all()
    done = programs.progress(ctx.db, rows, today(ctx.gym.timezone))
    people = [
        Follower(
            assignment_id=a.id,
            member_id=a.member_id,
            member=a.member.name,
            starts_on=a.starts_on,
            given_by=a.given_by,
            active_days=done[a.id][0],
            last_tick=done[a.id][1],
        )
        for a in rows
    ]
    return ProgramDetail(**_fields(program), followers=len(people), members=people)


@router.put("/programs/{id}")
def update_program(id: int, body: ProgramIn, ctx: Staff) -> Ok:
    program = _program(ctx, id)
    if body.kind != program.kind:
        raise NotFound("This plan is of another kind.")
    values = body.model_dump()
    program.name, program.note, program.days = body.name, body.note, programs.with_ids(values["days"])
    ctx.log(f"Changed the {program.kind} plan {program.name}")
    ctx.db.commit()
    return Ok()


@router.delete("/programs/{id}")
def delete_program(id: int, ctx: Staff) -> Ok:
    program = _program(ctx, id)
    programs.archive(ctx.db, program)
    ctx.log(f"Deleted the {program.kind} plan {program.name}")
    ctx.db.commit()
    return Ok()


@router.post("/programs/{id}/members", status_code=201)
def give_program(id: int, body: GiveIn, ctx: Staff) -> Ok:
    program, member = _program(ctx, id), ctx.get(Member, body.member_id)
    programs.give(ctx.db, ctx.gym, program, member, ctx.user.name)
    ctx.log(f"Gave {member.name} the {program.kind} plan {program.name}")
    ctx.db.commit()
    return Ok()


@router.delete("/assignments/{id}")
def end_assignment(id: int, ctx: Staff) -> Ok:
    assignment = ctx.get(Assignment, id)
    ctx.need(SWITCH[assignment.kind])
    assignment.live = None
    ctx.log(f"Took the {assignment.kind} plan {assignment.program.name} from {assignment.member.name}")
    ctx.db.commit()
    return Ok()
