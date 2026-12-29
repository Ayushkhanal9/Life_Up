"""Gym log service (v1.4): exercises, routines, logged sets, progression and PRs.

A finished gym session is saved as a normal lifting `Workout` (so the
calendar, training XP and STR keep working) plus one `SetLog` row per set.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from life_up.core import lifting as rules
from life_up.core import plan
from life_up.core.notes import starter_note
from life_up.db.fitness import FitnessService
from life_up.db.models import (
    AppFlag,
    Exercise,
    ExerciseNote,
    Routine,
    RoutineItem,
    SetLog,
    Workout,
    XpEvent,
)


@dataclass(frozen=True)
class RoutineItemView:
    exercise_id: int
    exercise: str
    sets: int
    reps: int


@dataclass(frozen=True)
class RoutineView:
    id: int
    name: str
    items: list[RoutineItemView]


@dataclass(frozen=True)
class PlannedExercise:
    """One exercise on the live workout screen."""

    exercise_id: int
    exercise: str
    sets: int
    reps: int
    last_sets: list[tuple[float, int]]  # what you did last time
    suggested: float | None  # the overload hint (None the first time)
    note: str = ""  # your note, or the starter one


@dataclass(frozen=True)
class FinishReport:
    workout_id: int
    prs: list[str]  # e.g. ["Chest Press 145×8"]
    pr_xp: int


class LiftingService:
    def __init__(self, sessions: sessionmaker, clock: Callable[[], datetime], fitness: FitnessService):
        self._sessions = sessions
        self._clock = clock
        self._fitness = fitness

    # ---------- exercises ----------

    def ensure_starter_exercises(self) -> None:
        with self._sessions.begin() as s:
            if s.scalar(select(func.count()).select_from(Exercise)):
                return
            for name in rules.STARTER_EXERCISES:
                s.add(Exercise(name=name))

    def ensure_plan(self) -> bool:
        """Load the plan's routines into this save (v1.7). True if it added any.

        Each batch runs once (a flag remembers it), so a routine you delete later
        stays deleted. Routines with the same name that already exist are left alone.
        """
        added = False
        for flag, names in plan.ROUTINE_BATCHES.items():
            with self._sessions() as s:
                if s.get(AppFlag, flag):
                    continue
                existing = {name.lower() for name in s.scalars(select(Routine.name))}
            for name in names:
                if name.lower() in existing:
                    continue
                items = plan.ROUTINES[name]
                self.save_routine(name, [(self.add_exercise(ex), sets, reps) for ex, sets, reps in items])
                added = True
            for name, extra in plan.ROUTINE_ADDITIONS.get(flag, {}).items():
                r = next((r for r in self.routines() if r.name.lower() == name.lower()), None)
                if r is None:
                    continue
                have = {i.exercise.lower() for i in r.items}
                new = [(ex, sets, reps) for ex, sets, reps in extra if ex.lower() not in have]
                if new:
                    items = [(i.exercise_id, i.sets, i.reps) for i in r.items]
                    items += [(self.add_exercise(ex), sets, reps) for ex, sets, reps in new]
                    self.save_routine(r.name, items, routine_id=r.id)
                    added = True
            with self._sessions.begin() as s:
                s.add(AppFlag(key=flag, value="loaded"))
        return added

    def exercises(self) -> list[tuple[int, str]]:
        with self._sessions() as s:
            return [(e.id, e.name) for e in s.scalars(select(Exercise).order_by(Exercise.name))]

    def add_exercise(self, name: str) -> int:
        """Add a custom exercise (or return the existing one with that name)."""
        name = name.strip()
        if not name:
            raise ValueError("exercise needs a name")
        with self._sessions.begin() as s:
            found = s.scalars(select(Exercise).where(func.lower(Exercise.name) == name.lower())).first()
            if found:
                return found.id
            e = Exercise(name=name)
            s.add(e)
            s.flush()
            return e.id

    # ---------- notes (v2.6) ----------

    def note(self, exercise_id: int) -> str:
        """Your note on an exercise, or its starter note if you never changed it."""
        with self._sessions() as s:
            mine = s.get(ExerciseNote, exercise_id)
            return mine.text if mine else starter_note(s.get(Exercise, exercise_id).name)

    def set_note(self, exercise_id: int, text: str) -> None:
        """Save your note. Text equal to the starter note goes back to using the starter."""
        text = text.strip()
        with self._sessions.begin() as s:
            mine = s.get(ExerciseNote, exercise_id)
            if text == starter_note(s.get(Exercise, exercise_id).name):
                if mine:
                    s.delete(mine)
            elif mine:
                mine.text = text
            else:
                s.add(ExerciseNote(exercise_id=exercise_id, text=text))

    # ---------- routines ----------

    def routines(self) -> list[RoutineView]:
        with self._sessions() as s:
            return [
                RoutineView(
                    r.id,
                    r.name,
                    [RoutineItemView(i.exercise_id, i.exercise.name, i.sets, i.reps) for i in r.items],
                )
                for r in s.scalars(select(Routine).order_by(Routine.name))
            ]

    def save_routine(
        self, name: str, items: list[tuple[int, int, int]], routine_id: int | None = None
    ) -> int:
        """Create or replace a routine. `items` = [(exercise_id, sets, reps), ...] in order."""
        if not name.strip() or not items:
            raise ValueError("a routine needs a name and at least one exercise")
        with self._sessions.begin() as s:
            r = s.get(Routine, routine_id) if routine_id else None
            if r is None:
                r = Routine(name=name.strip())
                s.add(r)
            r.name = name.strip()
            r.items = [
                RoutineItem(exercise_id=ex, position=i, sets=max(1, sets), reps=max(1, reps))
                for i, (ex, sets, reps) in enumerate(items)
            ]
            s.flush()
            return r.id

    def delete_routine(self, routine_id: int) -> None:
        with self._sessions.begin() as s:
            s.delete(s.get(Routine, routine_id))

    # ---------- the live workout ----------

    def last_sets(self, exercise_id: int) -> list[tuple[float, int]]:
        """Sets from the most recent workout that had this exercise."""
        with self._sessions() as s:
            last_workout = s.scalar(
                select(SetLog.workout_id)
                .join(Workout, Workout.id == SetLog.workout_id)
                .where(SetLog.exercise_id == exercise_id)
                .order_by(Workout.start.desc())
                .limit(1)
            )
            if last_workout is None:
                return []
            rows = s.scalars(
                select(SetLog)
                .where(SetLog.workout_id == last_workout, SetLog.exercise_id == exercise_id)
                .order_by(SetLog.set_no)
            )
            return [(r.weight_lb, r.reps) for r in rows]

    def plan(self, routine_id: int) -> list[PlannedExercise]:
        routine = next(r for r in self.routines() if r.id == routine_id)
        out = []
        for item in routine.items:
            last = self.last_sets(item.exercise_id)
            out.append(
                PlannedExercise(
                    item.exercise_id,
                    item.exercise,
                    item.sets,
                    item.reps,
                    last,
                    rules.suggest_weight(last, item.reps),
                    self.note(item.exercise_id),
                )
            )
        return out

    def finish(
        self, name: str, start: datetime, end: datetime, sets: list[tuple[int, int, float, int]]
    ) -> FinishReport:
        """Save a gym session. `sets` = [(exercise_id, set_no, weight_lb, reps), ...] (done sets only)."""
        sets = [x for x in sets if x[3] > 0]
        if not sets:
            raise ValueError("log at least one set")
        bests_before = {ex: self.best_e1rm(ex) for ex in {x[0] for x in sets}}
        minutes = max(1.0, round((end - start).total_seconds() / 60))
        kind = plan.ROUTINE_KIND.get(name, "lifting")  # cardio routines count toward END
        workout_id = self._fitness.add_workout(name, kind, minutes, start=start, notes="gym log")
        names = dict(self.exercises())
        prs, pr_xp = [], 0
        with self._sessions.begin() as s:
            for ex, set_no, weight, reps in sets:
                s.add(
                    SetLog(workout_id=workout_id, exercise_id=ex, set_no=set_no, weight_lb=weight, reps=reps)
                )
            for ex, before in bests_before.items():
                mine = [(w, r) for e, _, w, r in sets if e == ex]
                if rules.is_pr(mine, before):
                    top = max(mine, key=lambda wr: rules.e1rm(*wr))
                    prs.append(f"{names[ex]} {top[0]:g}×{top[1]}")
            pr_xp = min(len(prs) * rules.PR_XP, rules.PR_XP_CAP)
            if pr_xp:
                s.add(
                    XpEvent(
                        source="pr",
                        source_id=workout_id,
                        amount=pr_xp,
                        note=f"PR: {', '.join(prs)}",
                        for_date=start.date(),
                    )
                )
        return FinishReport(workout_id, prs, pr_xp)

    # ---------- progression ----------

    def best_e1rm(self, exercise_id: int) -> float:
        with self._sessions() as s:
            rows = s.execute(select(SetLog.weight_lb, SetLog.reps).where(SetLog.exercise_id == exercise_id))
            return rules.best_e1rm([(w, r) for w, r in rows])

    def history(self, exercise_id: int) -> list[tuple[date, float, float]]:
        """(day, top weight, best estimated 1RM) per workout, oldest first."""
        with self._sessions() as s:
            rows = s.execute(
                select(Workout.start, SetLog.weight_lb, SetLog.reps)
                .join(Workout, Workout.id == SetLog.workout_id)
                .where(SetLog.exercise_id == exercise_id)
                .order_by(Workout.start)
            ).all()
        by_workout: dict[datetime, list[tuple[float, int]]] = {}
        for start, w, r in rows:
            by_workout.setdefault(start, []).append((w, r))
        return [
            (start.date(), max(w for w, _ in sets), round(rules.best_e1rm(sets), 1))
            for start, sets in by_workout.items()
        ]

    def logged_exercises(self) -> list[tuple[int, str]]:
        """Exercises that have at least one logged set (for the progress picker)."""
        with self._sessions() as s:
            rows = s.execute(
                select(Exercise.id, Exercise.name)
                .join(SetLog, SetLog.exercise_id == Exercise.id)
                .group_by(Exercise.id)
                .order_by(Exercise.name)
            )
            return [(i, n) for i, n in rows]

    def summaries(self, workout_ids: list[int]) -> dict[int, str]:
        """Short text per gym-log workout, e.g. 'Chest Press 135×8 ×3 · Lat Pulldown 100×10'."""
        if not workout_ids:
            return {}
        with self._sessions() as s:
            rows = s.execute(
                select(SetLog.workout_id, Exercise.name, SetLog.weight_lb, SetLog.reps)
                .join(Exercise, Exercise.id == SetLog.exercise_id)
                .where(SetLog.workout_id.in_(workout_ids))
                .order_by(SetLog.workout_id, SetLog.id)
            ).all()
        grouped: dict[int, dict[str, list[tuple[float, int]]]] = {}
        for wid, name, w, r in rows:
            grouped.setdefault(wid, {}).setdefault(name, []).append((w, r))
        out = {}
        for wid, by_ex in grouped.items():
            parts = []
            for name, sets in by_ex.items():
                top = max(sets, key=lambda wr: rules.e1rm(*wr))
                parts.append(f"{name} {top[0]:g}×{top[1]}" + (f" ×{len(sets)}" if len(sets) > 1 else ""))
            out[wid] = " · ".join(parts)
        return out
