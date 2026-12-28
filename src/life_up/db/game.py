"""The game service: everything the UI can *do* goes through here.

It glues the pure rules in `core/` to the database. The UI never writes SQL
or touches the ORM directly; it calls these methods and gets back plain
dataclasses.
"""

import csv
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session, sessionmaker

from life_up.core import levels, penalties, rewards, streaks
from life_up.core import stats as stat_rules
from life_up.db.fitness import FitnessService
from life_up.db.lifting import LiftingService
from life_up.db.models import (
    AppFlag,
    Character,
    Completion,
    DayRecord,
    FocusSession,
    Quest,
    Skill,
    SkillEvent,
    Task,
    WeekRecord,
    Workout,
    XpEvent,
)
from life_up.db.skills import SkillsService
from life_up.db.stats import StatsService

FOCUS_XP = 10  # per finished Focus session (v1.3)


@dataclass(frozen=True)
class PlayerStatus:
    name: str
    total_xp: int
    level: levels.LevelInfo
    rank: str
    stage: int
    stage_name: str
    streak: int  # passed days in a row (counts today once today passes)
    today_done: int
    today_total: int


@dataclass(frozen=True)
class TaskView:
    id: int
    title: str
    kind: str
    difficulty: str
    quest_id: int | None
    quest_title: str | None
    done: bool
    xp: int  # XP it gives (or gave) right now


@dataclass(frozen=True)
class QuestView:
    id: int
    title: str
    description: str
    difficulty: str
    status: str
    steps: int
    steps_done: int
    xp: int

    @property
    def ready(self) -> bool:
        """All steps done, so the quest can be claimed."""
        return self.steps > 0 and self.steps == self.steps_done


@dataclass(frozen=True)
class PenaltyReport:
    days_checked: int
    xp_lost: int  # everything lost, including workouts_lost
    workouts_lost: int = 0  # from the weekly 3-workouts rule


class Game:
    def __init__(self, engine: Engine, clock: Callable[[], datetime] = datetime.now):
        self._sessions = sessionmaker(engine, expire_on_commit=False)
        self._clock = clock  # swappable so tests can time-travel
        self.stats = StatsService(self._sessions, clock)
        self.fitness = FitnessService(self._sessions, clock)
        self.fitness.after_change = self.stats.sync  # new workouts move STR / END
        self.lifting = LiftingService(self._sessions, clock, self.fitness)  # gym log (v1.4)
        self.lifting.ensure_starter_exercises()
        self.skills = SkillsService(self._sessions, clock)  # what Focus time goes into (v2.0)

    def _today(self) -> date:
        return self._clock().date()

    # ---------- player ----------

    def player_name(self) -> str | None:
        with self._sessions() as s:
            hero = s.scalars(select(Character)).first()
            return hero.name if hero else None

    def create_character(self, name: str) -> None:
        with self._sessions.begin() as s:
            s.add(Character(name=name.strip() or "Hero", created_at=self._clock()))

    def total_xp(self) -> int:
        with self._sessions() as s:
            return s.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)))

    def status(self) -> PlayerStatus:
        total = self.total_xp()
        info = levels.level_from_total_xp(total)
        stage = levels.stage_for_level(info.level)
        done, total_dailies = self._today_progress()
        streak = self._past_streak()
        if total_dailies and streaks.day_passes(done, total_dailies):
            streak += 1
        return PlayerStatus(
            name=self.player_name() or "Hero",
            total_xp=total,
            level=info,
            rank=levels.rank_for_level(info.level),
            stage=stage,
            stage_name=levels.stage_name(stage),
            streak=streak,
            today_done=done,
            today_total=total_dailies,
        )

    # ---------- creating things ----------

    def add_daily(self, title: str) -> int:
        return self._add_task(title, "daily", "easy", None)

    def add_todo(self, title: str, difficulty: str = "easy", quest_id: int | None = None) -> int:
        return self._add_task(title, "todo", difficulty, quest_id)

    def _add_task(self, title: str, kind: str, difficulty: str, quest_id: int | None) -> int:
        if difficulty not in rewards.DIFFICULTIES:
            raise ValueError(f"unknown difficulty {difficulty!r}")
        with self._sessions.begin() as s:
            task = Task(
                title=title.strip(),
                kind=kind,
                difficulty=difficulty,
                quest_id=quest_id,
                created_at=self._clock(),
            )
            s.add(task)
            s.flush()  # gives the task its id
            return task.id

    def add_quest(self, title: str, description: str = "", difficulty: str = "medium") -> int:
        with self._sessions.begin() as s:
            quest = Quest(
                title=title.strip(),
                description=description.strip(),
                difficulty=difficulty,
                created_at=self._clock(),
            )
            s.add(quest)
            s.flush()
            return quest.id

    def archive_task(self, task_id: int) -> None:
        """Hide a task. Kept in the database so past days are still judged right."""
        with self._sessions.begin() as s:
            s.get(Task, task_id).archived_at = self._clock()

    def delete_task(self, task_id: int) -> int:
        """Delete a task for good (it was a mistake). Takes back the XP it gave
        (for a daily: only today's; past days are already judged). Returns XP removed.
        Use archive_task to put away something you're done with and keep its history."""
        taken = self.undo_task(task_id)
        with self._sessions.begin() as s:
            for c in s.scalars(select(Completion).where(Completion.task_id == task_id)):
                s.delete(c)
            s.delete(s.get(Task, task_id))
        return taken

    # ---------- listing ----------

    def dailies(self) -> list[TaskView]:
        today = self._today()
        with self._sessions() as s:
            tasks = s.scalars(self._active_dailies_query(today)).all()
            done_ids = self._done_ids(s, today)
            xp = rewards.daily_xp(self._past_streak())
            return [self._view(t, t.id in done_ids, xp) for t in tasks]

    def todos(
        self, quest_id: int | None = None, include_done: bool = True, standalone: bool = False
    ) -> list[TaskView]:
        """Todos, oldest first. `quest_id` = only that quest's steps; `standalone` = only
        todos that aren't a quest step (the Todos tab)."""
        with self._sessions() as s:
            query = select(Task).where(Task.kind == "todo", Task.archived_at.is_(None))
            if quest_id is not None:
                query = query.where(Task.quest_id == quest_id)
            if standalone:
                query = query.where(Task.quest_id.is_(None))
            done_ids = self._done_ids(s)
            views = [
                self._view(t, t.id in done_ids, rewards.todo_xp(t.difficulty))
                for t in s.scalars(query.order_by(Task.created_at))
            ]
        if not include_done:
            views = [v for v in views if not v.done]
        return views

    def quests(self, status: str | None = "active") -> list[QuestView]:
        sql = "SELECT id, title, status, difficulty, steps, steps_done FROM v_quest_progress"
        with self._sessions() as s:
            rows = {r.id: r for r in s.execute(text(sql))}
            query = select(Quest).order_by(Quest.created_at)
            if status:
                query = query.where(Quest.status == status)
            return [
                QuestView(
                    id=q.id,
                    title=q.title,
                    description=q.description,
                    difficulty=q.difficulty,
                    status=q.status,
                    steps=rows[q.id].steps,
                    steps_done=rows[q.id].steps_done,
                    xp=rewards.quest_xp(q.difficulty),
                )
                for q in s.scalars(query)
            ]

    # ---------- completing things ----------

    def complete_task(self, task_id: int) -> int:
        """Tick a daily (for today) or a todo. Returns the XP gained."""
        today = self._today()
        with self._sessions.begin() as s:
            task = s.get(Task, task_id)
            if task.id in self._done_ids(s, today if task.kind == "daily" else None):
                return 0  # already done, don't pay twice
            if task.kind == "daily":
                xp = rewards.daily_xp(self._past_streak(s))
            else:
                xp = rewards.todo_xp(task.difficulty)
            s.add(Completion(task_id=task.id, for_date=today))
            s.add(XpEvent(source="task", source_id=task.id, amount=xp, note=task.title, for_date=today))
            return xp

    def undo_task(self, task_id: int) -> int:
        """Untick a task and take back exactly the XP it gave. Returns XP removed."""
        today = self._today()
        with self._sessions.begin() as s:
            task = s.get(Task, task_id)
            query = select(Completion).where(Completion.task_id == task_id)
            if task.kind == "daily":
                query = query.where(Completion.for_date == today)
            completion = s.scalars(query).first()
            if completion is None:
                return 0
            given = s.scalar(
                select(func.coalesce(func.sum(XpEvent.amount), 0)).where(
                    XpEvent.source == "task",
                    XpEvent.source_id == task_id,
                    XpEvent.for_date == completion.for_date,
                )
            )
            s.delete(completion)
            if given > 0:
                s.add(
                    XpEvent(
                        source="task",
                        source_id=task_id,
                        amount=-given,
                        note=f"Undo: {task.title}",
                        for_date=completion.for_date,
                    )
                )
            return given

    def complete_quest(self, quest_id: int) -> int:
        today = self._today()
        with self._sessions.begin() as s:
            quest = s.get(Quest, quest_id)
            if quest.status != "active":
                return 0
            xp = rewards.quest_xp(quest.difficulty)
            quest.status, quest.completed_at = "done", self._clock()
            s.add(XpEvent(source="quest", source_id=quest.id, amount=xp, note=quest.title, for_date=today))
            return xp

    def abandon_quest(self, quest_id: int) -> None:
        with self._sessions.begin() as s:
            s.get(Quest, quest_id).status = "abandoned"

    # ---------- the daily penalty job ----------

    def process_past_days(self) -> PenaltyReport:
        """Judge every finished day that hasn't been judged yet.

        Run on app start (and at midnight). Back-fills days the app was
        closed. Safe to run twice: judged days get a DayRecord and are skipped.
        """
        today = self._today()
        checked = lost = 0
        with self._sessions.begin() as s:
            last = s.scalars(select(DayRecord).order_by(DayRecord.day.desc())).first()
            if last:
                day, failed_before = last.day + timedelta(days=1), last.failed_days_in_row
            else:
                first_daily = s.scalar(select(func.min(Task.created_at)).where(Task.kind == "daily"))
                # no dailies ever: nothing to judge
                day, failed_before = (first_daily.date() if first_daily else today), 0

            while day < today:
                n_total = len(s.scalars(self._active_dailies_query(day)).all())
                n_done = len(self._done_ids(s, day, dailies_only=True))
                if n_total == 0:
                    # A day with no dailies is neutral: no penalty, streak untouched.
                    s.add(
                        DayRecord(day=day, n_done=0, n_total=0, passed=True, failed_days_in_row=failed_before)
                    )
                else:
                    result = penalties.judge_day(n_done, n_total, failed_before)
                    s.add(
                        DayRecord(
                            day=day,
                            n_done=n_done,
                            n_total=n_total,
                            passed=result.passed,
                            failed_days_in_row=result.failed_days_in_row,
                        )
                    )
                    lost += self._charge(s, day, result.missed_penalty, f"Missed {n_total - n_done} dailies")
                    lost += self._charge(s, day, result.decay, "Streak decay")
                    failed_before = result.failed_days_in_row
                checked += 1
                day += timedelta(days=1)
            workouts_lost = self._process_weeks(s, today)
        self.stats.sync()  # passed days add DIS, idle stats slip
        return PenaltyReport(days_checked=checked, xp_lost=lost + workouts_lost, workouts_lost=workouts_lost)

    def _process_weeks(self, s: Session, today: date) -> int:
        """Weekly rule: fewer than 3 workouts in a finished week (Mon-Sun) costs XP."""
        hero = s.scalars(select(Character)).first()
        if hero is None:
            return 0
        last = s.scalars(select(WeekRecord).order_by(WeekRecord.week_start.desc())).first()
        if last:
            week = last.week_start + timedelta(days=7)
        else:
            created = hero.created_at.date()
            week = created + timedelta(days=(7 - created.weekday()) % 7)  # first full week
        lost = 0
        while week + timedelta(days=7) <= today:
            begin = datetime.combine(week, datetime.min.time())
            n = len(
                s.scalars(
                    select(Workout.id).where(
                        Workout.start >= begin, Workout.start < begin + timedelta(days=7)
                    )
                ).all()
            )
            missed = stat_rules.missed_workouts(n)
            s.add(WeekRecord(week_start=week, workouts=n, missed=missed))
            note = f"Only {n} workout{'s' if n != 1 else ''} in week of {week:%b %d}"
            lost += self._charge(s, week + timedelta(days=6), missed * stat_rules.MISSED_WORKOUT_XP, note)
            week += timedelta(days=7)
        return lost

    # ---------- Focus timer (v1.3) ----------

    def complete_focus(
        self, start: datetime, minutes: float, label: str = "", skill_id: int | None = None
    ) -> int:
        """A finished Focus session: +10 XP, +INT and its minutes to a skill. Returns the XP given."""
        with self._sessions.begin() as s:
            if skill_id is not None and not label.strip():
                label = s.get(Skill, skill_id).name
            f = FocusSession(start=start, minutes=minutes, label=label.strip(), completed=True)
            s.add(f)
            s.flush()
            if skill_id is not None:
                s.add(SkillEvent(skill_id=skill_id, focus_id=f.id, minutes=minutes, day=start.date()))
            note = f"Focus: {f.label}" if f.label else "Focus session"
            s.add(XpEvent(source="focus", source_id=f.id, amount=FOCUS_XP, note=note, for_date=start.date()))
        self.stats.sync()
        return FOCUS_XP

    def abandon_focus(self, start: datetime, minutes: float, label: str = "") -> None:
        """Gave up early: kept for history, no XP, no penalty."""
        with self._sessions.begin() as s:
            s.add(FocusSession(start=start, minutes=minutes, label=label.strip(), completed=False))

    # ---------- small settings (v1.9) ----------

    def setting(self, key: str, default: str = "") -> str:
        """A saved app setting, e.g. "focus_sound" -> "on" / "off" (kept in app_flags)."""
        with self._sessions() as s:
            flag = s.get(AppFlag, key)
            return flag.value if flag else default

    def set_setting(self, key: str, value: str) -> None:
        with self._sessions.begin() as s:
            s.merge(AppFlag(key=key, value=value))

    def _charge(self, s: Session, day: date, penalty: int, note: str) -> int:
        if penalty <= 0:
            return 0
        s.flush()  # so the sum below sees earlier penalties from this run
        current = s.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)))
        amount = penalties.apply_floor(current, -penalty)
        if amount == 0:
            return 0
        s.add(XpEvent(source="penalty", amount=amount, note=note, for_date=day))
        return -amount

    # ---------- stats ----------

    def daily_xp(self, days: int = 14) -> list[tuple[date, int, int]]:
        """(day, xp_gained, xp_lost) for the last `days` days, oldest first, gaps filled with 0."""
        today = self._today()
        start = today - timedelta(days=days - 1)
        sql = text("SELECT day, xp_gained, xp_lost FROM v_daily_xp WHERE day >= :start")
        with self._sessions() as s:
            rows = {str(r.day): (r.xp_gained, r.xp_lost) for r in s.execute(sql, {"start": str(start)})}
        out = []
        for i in range(days):
            d = start + timedelta(days=i)
            gained, lost = rows.get(str(d), (0, 0))
            out.append((d, gained, lost))
        return out

    def longest_streak(self) -> int:
        with self._sessions() as s:
            results = s.scalars(
                select(DayRecord.passed).where(DayRecord.n_total > 0).order_by(DayRecord.day)
            ).all()
        return streaks.longest_streak(list(results))

    def counts(self) -> dict[str, int]:
        with self._sessions() as s:
            return {
                "todos_done": s.scalar(
                    select(func.count()).select_from(Completion).join(Task).where(Task.kind == "todo")
                ),
                "dailies_done": s.scalar(
                    select(func.count()).select_from(Completion).join(Task).where(Task.kind == "daily")
                ),
                "quests_done": s.scalar(
                    select(func.count()).select_from(Quest).where(Quest.status == "done")
                ),
            }

    def recent_events(self, limit: int = 15) -> list[XpEvent]:
        with self._sessions() as s:
            return list(s.scalars(select(XpEvent).order_by(XpEvent.id.desc()).limit(limit)))

    def export_csv(self, folder: Path) -> list[Path]:
        """Dump the main tables and views to CSV files (for Tableau / Power BI / Excel)."""
        folder.mkdir(parents=True, exist_ok=True)
        written = []
        with self._sessions() as s:
            for name in [
                "xp_events",
                "tasks",
                "quests",
                "completions",
                "day_records",
                "workouts",
                "pt_logs",
                "daily_energy",
                "body_weight",
                "stat_events",
                "focus_sessions",
                "week_records",
                "exercises",
                "routines",
                "routine_items",
                "set_logs",
                "skills",
                "skill_events",
                "skill_quests",
                "skill_credits",
                "skill_checks",
                "v_daily_xp",
                "v_quest_progress",
                "v_skill_weeks",
            ]:
                result = s.execute(text(f"SELECT * FROM {name}"))
                path = folder / f"{name}.csv"
                with path.open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(result.keys())
                    writer.writerows(result)
                written.append(path)
        return written

    # ---------- helpers ----------

    @staticmethod
    def _active_dailies_query(day: date):
        """Dailies that existed on `day` (created by then, not archived yet)."""
        day_end = datetime.combine(day + timedelta(days=1), datetime.min.time())
        day_start = datetime.combine(day, datetime.min.time())
        return (
            select(Task)
            .where(Task.kind == "daily", Task.created_at < day_end)
            .where((Task.archived_at.is_(None)) | (Task.archived_at >= day_start + timedelta(days=1)))
            .order_by(Task.created_at)
        )

    @staticmethod
    def _done_ids(s: Session, day: date | None = None, dailies_only: bool = False) -> set[int]:
        query = select(Completion.task_id)
        if day is not None:
            query = query.where(Completion.for_date == day)
        if dailies_only:
            query = query.join(Task).where(Task.kind == "daily")
        return set(s.scalars(query))

    def _today_progress(self) -> tuple[int, int]:
        daily = self.dailies()
        return sum(d.done for d in daily), len(daily)

    def _past_streak(self, s: Session | None = None) -> int:
        """Streak of passed days up to yesterday (today isn't judged yet)."""
        if s is None:
            with self._sessions() as new_session:
                return self._past_streak(new_session)
        results = s.scalars(
            select(DayRecord.passed).where(DayRecord.n_total > 0).order_by(DayRecord.day)
        ).all()
        return streaks.current_streak(list(results))

    @staticmethod
    def _view(task: Task, done: bool, xp: int) -> TaskView:
        return TaskView(
            id=task.id,
            title=task.title,
            kind=task.kind,
            difficulty=task.difficulty,
            quest_id=task.quest_id,
            quest_title=task.quest.title if task.quest else None,
            done=done,
            xp=xp,
        )
