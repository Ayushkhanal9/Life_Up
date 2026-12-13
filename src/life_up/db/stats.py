"""Character stats service (v1.3): turns workouts, Focus sessions and good days
into STR / END / INT / DIS, using the rules in `core/stats.py`.

Stats live in a ledger (`stat_events`) just like XP. `sync()` walks the days
since your hero was created and adds whatever is missing: a gain for each new
workout / Focus session / passed day, and a small slip for each day a stat sat
idle too long. Every row has a unique `ref`, so running it again is harmless.
"""

from collections import defaultdict
from collections.abc import Callable
from datetime import date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from life_up.core import stats as rules
from life_up.db.models import Character, DayRecord, FocusSession, StatEvent, Workout

KIND_TO_STAT = {"lifting": "STR", "cardio": "END"}


class StatsService:
    def __init__(self, sessions: sessionmaker, clock: Callable[[], datetime]):
        self._sessions = sessions
        self._clock = clock

    # ---------- reading ----------

    def values(self) -> dict[str, float]:
        """Current value of every stat (10 + its ledger rows)."""
        with self._sessions() as s:
            totals = dict.fromkeys(rules.STATS, rules.BASE)
            for e in s.scalars(select(StatEvent)):
                totals[e.stat] += e.amount
            return {k: round(v, 2) for k, v in totals.items()}

    def masteries(self) -> list[rules.Mastery]:
        return [rules.mastery(stat, value) for stat, value in self.values().items()]

    def focus_count(self) -> int:
        with self._sessions() as s:
            return len(s.scalars(select(FocusSession.id).where(FocusSession.completed)).all())

    # ---------- syncing ----------

    def sync(self) -> None:
        """Bring the stats ledger up to date. Safe to call as often as you like."""
        today = self._clock().date()
        with self._sessions.begin() as s:
            hero = s.scalars(select(Character)).first()
            if hero is None:
                return
            start = hero.created_at.date()
            self._drop_deleted_workouts(s)
            existing = list(s.scalars(select(StatEvent).order_by(StatEvent.day, StatEvent.id)))
            refs = {e.ref for e in existing}
            new_gains = [g for g in self._gains(s, start, today) if g[2] not in refs]

            by_day_existing = defaultdict(list)
            for e in existing:
                by_day_existing[e.day].append(e)
            by_day_new = defaultdict(list)
            for g in new_gains:
                by_day_new[g[0]].append(g)

            value = dict.fromkeys(rules.STATS, rules.BASE)
            last_active = dict.fromkeys(rules.STATS, start)
            first_day = min([start, *by_day_existing.keys()])
            day = first_day
            while day <= today:
                gained_today = dict.fromkeys(rules.STATS, 0.0)
                for e in by_day_existing.get(day, []):
                    value[e.stat] += e.amount
                    if e.amount > 0:
                        gained_today[e.stat] += e.amount
                        last_active[e.stat] = day
                for _, stat, ref, note in by_day_new.get(day, []):
                    last_active[stat] = day  # it counts as activity even if today's cap is full
                    amount = rules.capped_gain(value[stat], gained_today[stat])
                    if amount <= 0:
                        continue
                    s.add(StatEvent(stat=stat, amount=round(amount, 4), day=day, ref=ref, note=note))
                    value[stat] += amount
                    gained_today[stat] += amount
                if day < today:  # a day is only "idle" once it's over
                    for stat in rules.STATS:
                        ref = f"decay:{stat}:{day}"
                        if ref in refs:
                            continue
                        slip = rules.decay(value[stat], (day - last_active[stat]).days)
                        if slip > 0:
                            s.add(StatEvent(stat=stat, amount=-round(slip, 4), day=day, ref=ref, note="Idle"))
                            value[stat] -= slip
                day += timedelta(days=1)

    @staticmethod
    def _gains(s: Session, start: date, today: date) -> list[tuple[date, str, str, str]]:
        """Everything that earns a stat: (day, stat, ref, note)."""
        out = []
        start_dt = datetime.combine(start, datetime.min.time())
        for w in s.scalars(select(Workout).where(Workout.start >= start_dt)):
            stat = KIND_TO_STAT.get(w.kind)
            if stat and w.start.date() <= today:
                out.append((w.start.date(), stat, f"workout:{w.id}", w.activity))
        for f in s.scalars(select(FocusSession).where(FocusSession.completed)):
            out.append((f.start.date(), "INT", f"focus:{f.id}", f.label or "Focus session"))
        for r in s.scalars(select(DayRecord).where(DayRecord.passed, DayRecord.n_total > 0)):
            if r.day >= start:
                out.append((r.day, "DIS", f"dis:{r.day}", "Dailies done"))
        return sorted(out)

    @staticmethod
    def _drop_deleted_workouts(s: Session) -> None:
        ids = set(s.scalars(select(Workout.id)))
        stale = [
            e.id
            for e in s.scalars(select(StatEvent).where(StatEvent.ref.like("workout:%")))
            if int(e.ref.split(":")[1]) not in ids
        ]
        if stale:
            s.execute(delete(StatEvent).where(StatEvent.id.in_(stale)))
