"""SQLAlchemy table definitions.

The key table is `xp_events`: an append-only ledger. Level, rank and total
XP are never stored; they are always worked out by summing this table.
"""

from datetime import date, datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now() -> datetime:
    return datetime.now()


class Base(DeclarativeBase):
    pass


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(default=now)


class Quest(Base):
    __tablename__ = "quests"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(default="")
    difficulty: Mapped[str] = mapped_column(String(10), default="medium")
    status: Mapped[str] = mapped_column(String(10), default="active")  # active | done | abandoned
    created_at: Mapped[datetime] = mapped_column(default=now)
    completed_at: Mapped[datetime | None]

    tasks: Mapped[list["Task"]] = relationship(back_populates="quest")


class Task(Base):
    """A todo (one-off) or a daily (repeats every day)."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(10))  # todo | daily
    difficulty: Mapped[str] = mapped_column(String(10), default="easy")
    quest_id: Mapped[int | None] = mapped_column(ForeignKey("quests.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)
    archived_at: Mapped[datetime | None]  # dailies are archived, not deleted, to keep history right

    quest: Mapped[Quest | None] = relationship(back_populates="tasks")


class Completion(Base):
    """One tick of a task. Dailies get one row per day (`for_date`)."""

    __tablename__ = "completions"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    for_date: Mapped[date]
    completed_at: Mapped[datetime] = mapped_column(default=now)


class XpEvent(Base):
    """One line in the XP ledger. Amount can be negative (penalties, undos)."""

    __tablename__ = "xp_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(10))  # task | quest | health | bonus | penalty
    source_id: Mapped[int | None]
    amount: Mapped[int]
    note: Mapped[str] = mapped_column(default="")
    for_date: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(default=now)


class DayRecord(Base):
    """A finished day that has been judged. Its existence makes the
    penalty job idempotent: a day with a record is never charged twice."""

    __tablename__ = "day_records"

    day: Mapped[date] = mapped_column(primary_key=True)
    n_done: Mapped[int]
    n_total: Mapped[int]
    passed: Mapped[bool]
    failed_days_in_row: Mapped[int]
    processed_at: Mapped[datetime] = mapped_column(default=now)


class Workout(Base):
    """One workout, typed in by hand or imported from Apple Health."""

    __tablename__ = "workouts"

    id: Mapped[int] = mapped_column(primary_key=True)
    activity: Mapped[str] = mapped_column(String(80))  # e.g. "Running", "Traditional Strength Training"
    kind: Mapped[str] = mapped_column(String(10))  # cardio | lifting | other
    start: Mapped[datetime]
    minutes: Mapped[float]
    active_kcal: Mapped[float | None]
    distance_km: Mapped[float | None]
    notes: Mapped[str] = mapped_column(default="")
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual | apple
    external_id: Mapped[str | None] = mapped_column(unique=True)  # stops double imports
    created_at: Mapped[datetime] = mapped_column(default=now)


class PtLog(Base):
    """One physical-therapy exercise done on a day."""

    __tablename__ = "pt_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[date]
    name: Mapped[str] = mapped_column(String(80))
    sets: Mapped[int | None]
    reps: Mapped[int | None]
    notes: Mapped[str] = mapped_column(default="")
    created_at: Mapped[datetime] = mapped_column(default=now)


class DailyEnergy(Base):
    """Calories burned on a day. Total = active + basal (resting)."""

    __tablename__ = "daily_energy"

    day: Mapped[date] = mapped_column(primary_key=True)
    active_kcal: Mapped[float] = mapped_column(default=0)
    basal_kcal: Mapped[float] = mapped_column(default=0)
    source: Mapped[str] = mapped_column(String(20), default="manual")


class BodyWeight(Base):
    """One weigh-in per day, stored in pounds."""

    __tablename__ = "body_weight"

    day: Mapped[date] = mapped_column(primary_key=True)
    lb: Mapped[float]
    source: Mapped[str] = mapped_column(String(20), default="manual")


class StatEvent(Base):
    """One line in the stats ledger (v1.3). A stat = 10 + the sum of its rows.

    `ref` names what caused it (e.g. "workout:12", "focus:3", "dis:2026-12-12",
    "decay:STR:2026-12-12") and is unique, so syncing twice never double-counts.
    """

    __tablename__ = "stat_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    stat: Mapped[str] = mapped_column(String(3))  # STR | END | INT | DIS
    amount: Mapped[float]
    day: Mapped[date]
    ref: Mapped[str] = mapped_column(String(60), unique=True)
    note: Mapped[str] = mapped_column(default="")
    created_at: Mapped[datetime] = mapped_column(default=now)


class FocusSession(Base):
    """One finished (or abandoned) Pomodoro focus session."""

    __tablename__ = "focus_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    start: Mapped[datetime]
    minutes: Mapped[float]
    label: Mapped[str] = mapped_column(default="")
    completed: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=now)


class WeekRecord(Base):
    """A finished week checked against the 3-workouts rule, so it's charged once."""

    __tablename__ = "week_records"

    week_start: Mapped[date] = mapped_column(primary_key=True)  # a Monday
    workouts: Mapped[int]
    missed: Mapped[int]
    processed_at: Mapped[datetime] = mapped_column(default=now)


# ---------- gym log (v1.4) ----------


class Exercise(Base):
    """A lift you can log, e.g. "Chest Press"."""

    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    created_at: Mapped[datetime] = mapped_column(default=now)


class ExerciseNote(Base):
    """Your own note on an exercise (v2.6). No row = show the starter note; "" = you cleared it."""

    __tablename__ = "exercise_notes"

    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), primary_key=True)
    text: Mapped[str]
    updated_at: Mapped[datetime] = mapped_column(default=now, onupdate=now)


class Routine(Base):
    """A saved workout plan, e.g. "Push day"."""

    __tablename__ = "routines"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(default=now)
    items: Mapped[list["RoutineItem"]] = relationship(
        order_by="RoutineItem.position", cascade="all, delete-orphan"
    )


class RoutineItem(Base):
    """One exercise in a routine, with its target sets x reps."""

    __tablename__ = "routine_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    routine_id: Mapped[int] = mapped_column(ForeignKey("routines.id"))
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    position: Mapped[int]
    sets: Mapped[int] = mapped_column(default=3)
    reps: Mapped[int] = mapped_column(default=10)
    exercise: Mapped[Exercise] = relationship()


class SetLog(Base):
    """One set done in a workout: weight (lb) x reps."""

    __tablename__ = "set_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int] = mapped_column(ForeignKey("workouts.id"))
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    set_no: Mapped[int]
    weight_lb: Mapped[float]
    reps: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=now)


class Skill(Base):
    """Something you're learning, e.g. "Python" (v2.0). Hidden, not deleted, to keep its hours."""

    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    icon: Mapped[str] = mapped_column(String(40), default="SCHOOL_ROUNDED")
    topics: Mapped[str] = mapped_column(default="")
    position: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=now)
    archived_at: Mapped[datetime | None]


class SkillEvent(Base):
    """Focus minutes that went into a skill. One session counts toward one skill, once."""

    __tablename__ = "skill_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"))
    focus_id: Mapped[int] = mapped_column(ForeignKey("focus_sessions.id"), unique=True)
    minutes: Mapped[float]
    day: Mapped[date]


class SkillCredit(Base):
    """Past work counted toward a skill, at most once per skill (v2.1). Not Focus time."""

    __tablename__ = "skill_credits"

    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), primary_key=True)
    minutes: Mapped[float]
    note: Mapped[str] = mapped_column(default="")
    created_at: Mapped[datetime] = mapped_column(default=now)


class SkillCheck(Base):
    """One thing you can do without help, from a skill's checklist (v2.3). Unticking deletes the row."""

    __tablename__ = "skill_checks"

    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), primary_key=True)
    item: Mapped[str] = mapped_column(String(20), primary_key=True)  # a key in core/skill_lists.py
    learned_at: Mapped[datetime] = mapped_column(default=now)


class SkillQuest(Base):
    """Marks a quest as the proof project of a skill. Finishing it earns the skill's star."""

    __tablename__ = "skill_quests"

    quest_id: Mapped[int] = mapped_column(ForeignKey("quests.id"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"))


class AppFlag(Base):
    """Small one-off markers, e.g. "the training plan was loaded" (v1.7)."""

    __tablename__ = "app_flags"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(default="")
