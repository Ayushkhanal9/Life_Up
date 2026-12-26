"""Skill levels (v2.0): Focus minutes turn into titles, Novice to Grandmaster.

Pure rules, no database. A skill's title comes from its lifetime Focus hours.
From Advanced up, hours alone aren't enough: the skill also needs a proof star,
earned by finishing a real project. Skills never drop: a missed week costs nothing.
"""

from dataclasses import dataclass

# (hours needed, title). Tune the curve here.
TITLES = [
    (0, "Novice"),
    (5, "Beginner"),
    (25, "Intermediate"),
    (50, "Advanced"),
    (150, "Expert"),
    (500, "Master"),
    (1000, "Grandmaster"),
]
# First title that needs a proof star. None = hours alone are enough all the way up.
PROOF_FROM: str | None = "Advanced"
DIVISIONS = ("I", "II", "III")  # small steps inside Beginner..Master


@dataclass(frozen=True)
class SkillLevel:
    tier: int  # 0 = Novice
    title: str
    division: str  # "I" | "II" | "III", or "" for the first and last title
    hours: float
    next_title: str | None
    hours_left: float  # to the next title (0 when only the star is missing)
    progress: float  # 0..1 toward the next title
    needs_proof: bool  # the next title needs a star this skill doesn't have yet

    @property
    def name(self) -> str:
        return f"{self.title} {self.division}".strip()

    @property
    def blocked(self) -> bool:
        """Enough hours for the next title, but no proof star yet."""
        return self.needs_proof and self.hours_left == 0


def skill_level(minutes: float, starred: bool = False) -> SkillLevel:
    hours = max(0.0, minutes) / 60
    tier = max(i for i, (need, _) in enumerate(TITLES) if hours >= need)
    gate = next((i for i, (_, name) in enumerate(TITLES) if name == PROOF_FROM), len(TITLES))
    if not starred:
        tier = min(tier, gate - 1)
    need, title = TITLES[tier]
    if tier + 1 == len(TITLES):
        return SkillLevel(tier, title, "", hours, None, 0.0, 1.0, False)
    next_need, next_title = TITLES[tier + 1]
    progress = min(1.0, (hours - need) / (next_need - need))
    division = DIVISIONS[min(2, int(progress * 3))] if tier else ""
    return SkillLevel(
        tier=tier,
        title=title,
        division=division,
        hours=hours,
        next_title=next_title,
        hours_left=max(0.0, next_need - hours),
        progress=progress,
        needs_proof=not starred and tier + 1 >= gate,
    )
