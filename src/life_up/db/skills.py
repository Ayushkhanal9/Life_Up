"""Skills service (v2.0): which skills you're learning and the Focus time in each.

Time is a ledger like XP: one `skill_events` row per finished Focus session.
Hours, titles and stars are never stored, always worked out from the rows.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from life_up.core import skill_tree, study_plan
from life_up.core.skill_tree import RoleProgress
from life_up.core.skills import SkillLevel, skill_level
from life_up.db.models import AppFlag, Completion, Quest, Skill, SkillCredit, SkillEvent, SkillQuest, Task

# Each batch of skills loads once per save, so a skill you hide later stays hidden.
BATCHES = {"study_plan_v1": study_plan.SKILLS, "skill_tree_v1": skill_tree.NEW_SKILLS}
DEFAULT_ICON = "SCHOOL_ROUNDED"


@dataclass(frozen=True)
class SkillView:
    id: int
    name: str
    icon: str
    topics: str
    minutes: float  # Focus time plus any head start
    starred: bool
    level: SkillLevel
    proof_quest_id: int | None  # the proof quest being worked on, if any
    proof_title: str | None
    proof_steps: int
    proof_done: int
    head_start: bool = False  # past work was counted (see skill_tree.HEAD_START)

    @property
    def started(self) -> bool:
        return self.minutes > 0 or self.starred or self.proof_quest_id is not None


def roles_for(skills: list[SkillView]) -> dict[str, RoleProgress]:
    minutes = {k.name: k.minutes for k in skills}
    starred = {k.name for k in skills if k.starred}
    return {r.name: skill_tree.role_progress(r, minutes, starred) for r in skill_tree.ROLES}


class SkillsService:
    def __init__(self, sessions: sessionmaker, clock: Callable[[], datetime]):
        self._sessions = sessions
        self._clock = clock

    # ---------- setting up ----------

    def ensure_plan(self) -> bool:
        """Load the study plan's skills and the rest of the tree, once per save. True if it added any."""
        added = False
        with self._sessions.begin() as s:
            for flag, batch in BATCHES.items():
                if s.get(AppFlag, flag):
                    continue
                for p in batch:
                    mine = self._find(s, p.name)
                    if mine is None:
                        self._new(s, p.name, p.icon, p.topics)
                        added = True
                    elif not mine.topics:  # you added it by hand: keep its hours, fill in the rest
                        mine.name, mine.icon, mine.topics = p.name, p.icon, p.topics
                s.add(AppFlag(key=flag, value="loaded"))
        return added

    def add(self, name: str) -> int:
        """Add a skill. An existing name (any capitals) is reused, and un-hidden if needed."""
        name = " ".join(name.split())
        if not name:
            raise ValueError("a skill needs a name")
        with self._sessions.begin() as s:
            skill = self._find(s, name) or self._new(s, name, DEFAULT_ICON, "")
            skill.archived_at = None
            s.flush()
            return skill.id

    def archive(self, skill_id: int) -> None:
        """Hide a skill. Its hours are kept; adding the same name brings it back."""
        with self._sessions.begin() as s:
            s.get(Skill, skill_id).archived_at = self._clock()

    # ---------- reading ----------

    def all(self) -> list[SkillView]:
        """Every visible skill, in plan order (your own come last)."""
        with self._sessions() as s:
            skills = s.scalars(
                select(Skill).where(Skill.archived_at.is_(None)).order_by(Skill.position, Skill.id)
            ).all()
            minutes = dict(
                s.execute(
                    select(SkillEvent.skill_id, func.sum(SkillEvent.minutes)).group_by(SkillEvent.skill_id)
                ).all()
            )
            credits = dict(s.execute(select(SkillCredit.skill_id, SkillCredit.minutes)).all())
            return [
                self._view(s, k, minutes.get(k.id, 0.0) + credits.get(k.id, 0.0), k.id in credits)
                for k in skills
            ]

    def get(self, skill_id: int) -> SkillView | None:
        return next((k for k in self.all() if k.id == skill_id), None)

    def for_quest(self, quest_id: int) -> SkillView | None:
        """The skill a quest proves, if it is a proof quest."""
        with self._sessions() as s:
            link = s.get(SkillQuest, quest_id)
        return self.get(link.skill_id) if link else None

    def last_used(self) -> int | None:
        with self._sessions() as s:
            return s.scalars(select(SkillEvent.skill_id).order_by(SkillEvent.id.desc())).first()

    # ---------- roles on the tree ----------

    def roles(self) -> dict[str, RoleProgress]:
        """Progress toward every job role. Hidden skills keep their hours but don't count."""
        return roles_for(self.all())

    def set_head_start(self, skill_id: int, on: bool) -> None:
        """Count past work toward a skill, once, or take it back."""
        with self._sessions.begin() as s:
            skill, credit = s.get(Skill, skill_id), s.get(SkillCredit, skill_id)
            if on and credit is None:
                hours, note = skill_tree.HEAD_START[skill.name]
                s.add(SkillCredit(skill_id=skill_id, minutes=hours * 60, note=note, created_at=self._clock()))
            elif not on and credit:
                s.delete(credit)

    # ---------- proof quests ----------

    def start_proof(self, skill_id: int, title: str | None = None) -> int:
        """Turn a skill's proof project into a quest and return its id.

        Planned skills know their project; for your own skills pass a `title`.
        Tapping twice returns the quest that is already running.
        """
        now = self._clock()
        with self._sessions.begin() as s:
            skill = s.get(Skill, skill_id)
            running = next((q for q in self._proofs(s, skill_id) if q.status == "active"), None)
            if running:
                return running.id
            plan = skill_tree.ALL_SKILLS.get(skill.name)
            if not (title or plan):
                raise ValueError(f"{skill.name} needs a proof project title")
            about = f"Proof for {skill.name}."
            if plan and plan.builds_on:
                about += f" Also uses {', '.join(plan.builds_on)}."
            quest = Quest(
                title=(title or plan.proof).strip(),
                description=about,
                difficulty=plan.difficulty if plan else "medium",
                created_at=now,
            )
            s.add(quest)
            s.flush()
            s.add(SkillQuest(quest_id=quest.id, skill_id=skill_id))
            for step in plan.steps if plan and not title else ():
                s.add(Task(title=step, kind="todo", difficulty="easy", quest_id=quest.id, created_at=now))
            return quest.id

    # ---------- helpers ----------

    @staticmethod
    def _find(s: Session, name: str) -> Skill | None:
        return s.scalars(select(Skill).where(func.lower(Skill.name) == name.lower())).first()

    def _new(self, s: Session, name: str, icon: str, topics: str) -> Skill:
        last = s.scalar(select(func.max(Skill.position)))
        position = 0 if last is None else last + 1
        skill = Skill(name=name, icon=icon, topics=topics, position=position, created_at=self._clock())
        s.add(skill)
        s.flush()
        return skill

    @staticmethod
    def _proofs(s: Session, skill_id: int) -> list[Quest]:
        query = select(Quest).join(SkillQuest, SkillQuest.quest_id == Quest.id)
        return list(s.scalars(query.where(SkillQuest.skill_id == skill_id).order_by(Quest.id)))

    @staticmethod
    def _steps(s: Session, quest_id: int) -> tuple[int, int]:
        """(steps, steps done) of a quest."""
        ids = set(s.scalars(select(Task.id).where(Task.quest_id == quest_id)))
        done = set(s.scalars(select(Completion.task_id).where(Completion.task_id.in_(ids))))
        return len(ids), len(done)

    def _view(self, s: Session, skill: Skill, minutes: float, head_start: bool) -> SkillView:
        starred, running, steps = False, None, (0, 0)
        for q in self._proofs(s, skill.id):
            total, done = self._steps(s, q.id)
            if q.status == "done" and total and done == total:
                starred = True  # "Finish early" gives the quest's XP but not the star
            elif q.status == "active":
                running, steps = q, (total, done)
        plan = skill_tree.ALL_SKILLS.get(skill.name)
        return SkillView(
            id=skill.id,
            name=skill.name,
            icon=skill.icon,
            topics=skill.topics,
            minutes=minutes,
            starred=starred,
            level=skill_level(minutes, starred),
            proof_quest_id=running.id if running else None,
            proof_title=running.title if running else (plan.proof if plan else None),
            proof_steps=steps[0],
            proof_done=steps[1],
            head_start=head_start,
        )
