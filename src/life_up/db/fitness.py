"""The fitness service: workouts, PT, calories, weight, Health imports and training XP.

Reached through `game.fitness`. Like `Game`, it returns plain dataclasses to the UI.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from life_up.core import fitness as rules
from life_up.core.penalties import apply_floor
from life_up.db.models import BodyWeight, Character, DailyEnergy, PtLog, SetLog, Workout, XpEvent
from life_up.health.records import HealthBatch


@dataclass(frozen=True)
class WorkoutView:
    id: int
    activity: str
    kind: str
    start: datetime
    minutes: float
    active_kcal: float | None
    distance_km: float | None
    source: str


@dataclass(frozen=True)
class PtView:
    id: int
    day: date
    name: str
    sets: int | None
    reps: int | None


@dataclass(frozen=True)
class EnergyDay:
    day: date
    active: float
    basal: float

    @property
    def total(self) -> float:
        return self.active + self.basal


@dataclass(frozen=True)
class CalendarDay:
    kind: str | None  # "cardio" | "lifting" | "both" | "other" | None
    pt: bool
    minutes: float


@dataclass(frozen=True)
class ImportReport:
    workouts_added: int
    energy_days: int
    weights: int
    xp_change: int


class FitnessService:
    def __init__(self, sessions: sessionmaker, clock: Callable[[], datetime]):
        self._sessions = sessions
        self._clock = clock
        self.after_change: Callable[[], None] = lambda: None  # Game hooks stat syncing in here

    def _today(self) -> date:
        return self._clock().date()

    # ---------- workouts ----------

    def add_workout(
        self,
        activity: str,
        kind: str,
        minutes: float,
        active_kcal: float | None = None,
        start: datetime | None = None,
        notes: str = "",
    ) -> int:
        if kind not in rules.KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        start = start or self._clock()
        with self._sessions.begin() as s:
            w = Workout(
                activity=activity.strip() or "Workout",
                kind=kind,
                start=start,
                minutes=minutes,
                active_kcal=active_kcal,
                notes=notes,
            )
            s.add(w)
            s.flush()
            self._sync_xp(s, start.date())
            new_id = w.id
        self.after_change()
        return new_id

    def delete_workout(self, workout_id: int) -> None:
        with self._sessions.begin() as s:
            w = s.get(Workout, workout_id)
            day = w.start.date()
            # its gym-log sets and PR bonus go with it
            s.execute(delete(SetLog).where(SetLog.workout_id == workout_id))
            s.execute(delete(XpEvent).where(XpEvent.source == "pr", XpEvent.source_id == workout_id))
            s.delete(w)
            s.flush()
            self._sync_xp(s, day)
        self.after_change()

    def workouts(self, first: date, last: date) -> list[WorkoutView]:
        """Workouts from `first` to `last` (both included), newest first."""
        with self._sessions() as s:
            rows = s.scalars(
                select(Workout)
                .where(Workout.start >= _start_of(first), Workout.start < _start_of(last + timedelta(days=1)))
                .order_by(Workout.start.desc())
            )
            return [
                WorkoutView(
                    w.id, w.activity, w.kind, w.start, w.minutes, w.active_kcal, w.distance_km, w.source
                )
                for w in rows
            ]

    # ---------- PT ----------

    def add_pt(
        self, name: str, sets: int | None = None, reps: int | None = None, day: date | None = None
    ) -> int:
        day = day or self._today()
        with self._sessions.begin() as s:
            log = PtLog(day=day, name=name.strip(), sets=sets, reps=reps)
            s.add(log)
            s.flush()
            self._sync_xp(s, day)
            return log.id

    def delete_pt(self, pt_id: int) -> None:
        with self._sessions.begin() as s:
            log = s.get(PtLog, pt_id)
            day = log.day
            s.delete(log)
            s.flush()
            self._sync_xp(s, day)

    def pt_logs(self, day: date | None = None) -> list[PtView]:
        day = day or self._today()
        with self._sessions() as s:
            rows = s.scalars(select(PtLog).where(PtLog.day == day).order_by(PtLog.id))
            return [PtView(p.id, p.day, p.name, p.sets, p.reps) for p in rows]

    def pt_favourites(self, limit: int = 8) -> list[str]:
        """The PT exercises you log most, for one-tap buttons."""
        with self._sessions() as s:
            rows = s.execute(
                select(PtLog.name, func.count())
                .group_by(PtLog.name)
                .order_by(func.count().desc())
                .limit(limit)
            )
            return [name for name, _ in rows]

    # ---------- calories & weight ----------

    def set_energy(self, active: float, basal: float, day: date | None = None) -> None:
        day = day or self._today()
        with self._sessions.begin() as s:
            row = s.get(DailyEnergy, day) or DailyEnergy(day=day)
            row.active_kcal, row.basal_kcal, row.source = active, basal, "manual"
            s.add(row)
            s.flush()
            self._sync_xp(s, day)

    def energy(self, days: int = 14) -> list[EnergyDay]:
        """Calories for the last `days` days, oldest first, gaps filled with 0."""
        start = self._today() - timedelta(days=days - 1)
        with self._sessions() as s:
            rows = {r.day: r for r in s.scalars(select(DailyEnergy).where(DailyEnergy.day >= start))}
        out = []
        for i in range(days):
            d = start + timedelta(days=i)
            r = rows.get(d)
            out.append(EnergyDay(d, r.active_kcal if r else 0, r.basal_kcal if r else 0))
        return out

    def set_weight(self, lb: float, day: date | None = None) -> None:
        day = day or self._today()
        with self._sessions.begin() as s:
            row = s.get(BodyWeight, day) or BodyWeight(day=day, lb=lb)
            row.lb, row.source = lb, "manual"
            s.add(row)

    def weights(self, days: int = 90) -> list[tuple[date, float]]:
        start = self._today() - timedelta(days=days - 1)
        with self._sessions() as s:
            rows = s.scalars(select(BodyWeight).where(BodyWeight.day >= start).order_by(BodyWeight.day))
            return [(r.day, r.lb) for r in rows]

    # ---------- calendar ----------

    def calendar_month(self, year: int, month: int) -> dict[date, CalendarDay]:
        first = date(year, month, 1)
        last = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        kinds: dict[date, set[str]] = defaultdict(set)
        minutes: dict[date, float] = defaultdict(float)
        for w in self.workouts(first, last):
            kinds[w.start.date()].add(w.kind)
            minutes[w.start.date()] += w.minutes
        with self._sessions() as s:
            pt_days = set(s.scalars(select(PtLog.day).where(PtLog.day >= first, PtLog.day <= last)))
        return {
            d: CalendarDay(
                kind=rules.day_kind(kinds.get(d, set())), pt=d in pt_days, minutes=minutes.get(d, 0)
            )
            for d in set(kinds) | pt_days
        }

    def week_summary(self) -> dict[str, float]:
        today = self._today()
        week = self.workouts(today - timedelta(days=6), today)
        return {
            "workouts": len(week),
            "minutes": sum(w.minutes for w in week),
            "cardio": sum(1 for w in week if w.kind == rules.CARDIO),
            "lifting": sum(1 for w in week if w.kind == rules.LIFTING),
        }

    # ---------- Apple Health import ----------

    def last_import_day(self) -> date | None:
        """Where the next import can start: a few days before the newest Apple data (None = read all)."""
        with self._sessions() as s:
            newest = s.scalar(select(func.max(DailyEnergy.day)).where(DailyEnergy.source != "manual"))
        return newest - timedelta(days=3) if newest else None

    def import_health(self, batch: HealthBatch, source: str = "apple") -> ImportReport:
        """Save a batch from any importer. Safe to run twice: known workouts are skipped."""
        touched: set[date] = set()
        added = 0
        with self._sessions.begin() as s:
            known = set(s.scalars(select(Workout.external_id).where(Workout.external_id.is_not(None))))
            for w in batch.workouts:
                if w.external_id in known or w.minutes <= 0:
                    continue
                known.add(w.external_id)
                twin = self._logged_twin(s, w) if rules.classify(w.activity) == "lifting" else None
                if twin is not None:  # you logged this session in the gym log: merge, don't double count
                    twin.external_id = w.external_id
                    twin.active_kcal = twin.active_kcal or w.active_kcal
                    continue
                s.add(
                    Workout(
                        activity=rules.pretty_activity(w.activity),
                        kind=rules.classify(w.activity),
                        start=w.start,
                        minutes=w.minutes,
                        active_kcal=w.active_kcal,
                        distance_km=w.distance_km,
                        source=source,
                        external_id=w.external_id,
                    )
                )
                touched.add(w.start.date())
                added += 1
            for e in batch.energy:
                row = s.get(DailyEnergy, e.day) or DailyEnergy(day=e.day)
                if e.active_kcal is not None:
                    row.active_kcal = round(e.active_kcal)
                if e.basal_kcal is not None:
                    row.basal_kcal = round(e.basal_kcal)
                row.source = source
                s.add(row)
                touched.add(e.day)
            for wt in batch.weights:
                row = s.get(BodyWeight, wt.day) or BodyWeight(day=wt.day, lb=wt.lb)
                row.lb, row.source = wt.lb, source
                s.add(row)
            s.flush()
            xp = sum(self._sync_xp(s, d) for d in sorted(touched))
        if added:
            self.after_change()
        return ImportReport(added, len(batch.energy), len(batch.weights), xp)

    @staticmethod
    def _logged_twin(s: Session, w) -> Workout | None:
        """A gym-log workout (manual, with sets) that overlaps this imported one, give or take 15 min."""
        slack = timedelta(minutes=15)
        for m in s.scalars(
            select(Workout).where(
                Workout.source == "manual",
                Workout.external_id.is_(None),
                Workout.kind == "lifting",
                Workout.start <= w.start + timedelta(minutes=w.minutes) + slack,
                Workout.start >= w.start - timedelta(hours=4),
            )
        ):
            overlaps = m.start - slack <= w.start + timedelta(minutes=w.minutes) and (
                w.start <= m.start + timedelta(minutes=m.minutes) + slack
            )
            has_sets = s.scalar(select(SetLog.id).where(SetLog.workout_id == m.id).limit(1)) is not None
            if overlaps and has_sets:
                return m
        return None

    # ---------- training XP ----------

    def _sync_xp(self, s: Session, day: date) -> int:
        """Make the ledger's training XP for `day` match what the day is worth now.

        Adds the difference as one XpEvent, so it works for new, edited and
        deleted entries alike, and running it twice changes nothing. Days from
        before your hero was created give no XP (so importing years of Health
        history doesn't hand out a mountain of XP).
        """
        hero = s.scalars(select(Character)).first()
        if hero is None or day < hero.created_at.date() or day > self._today():
            return 0
        minutes = s.scalar(
            select(func.coalesce(func.sum(Workout.minutes), 0)).where(
                Workout.start >= _start_of(day), Workout.start < _start_of(day + timedelta(days=1))
            )
        )
        energy = s.get(DailyEnergy, day)
        pt = s.scalar(select(func.count()).select_from(PtLog).where(PtLog.day == day))
        target = rules.fitness_xp(minutes, energy.active_kcal if energy else 0, pt)
        given = s.scalar(
            select(func.coalesce(func.sum(XpEvent.amount), 0)).where(
                XpEvent.source == "health", XpEvent.for_date == day
            )
        )
        change = target - given
        if change:
            total = s.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)))
            change = apply_floor(total, change)
            s.add(XpEvent(source="health", amount=change, note="Training", for_date=day))
        return change

    def clear_all(self) -> None:  # handy for tests / starting over
        with self._sessions.begin() as s:
            for table in (Workout, PtLog, DailyEnergy, BodyWeight):
                s.execute(delete(table))


def _start_of(day: date) -> datetime:
    return datetime.combine(day, datetime.min.time())
