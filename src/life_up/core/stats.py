"""Character stats (STR, END, INT, DIS) and their mastery tiers.

Pure rules, no database. Everyone starts at 10, "an average human". Gains
shrink as a stat grows, a stat you neglect slips back toward 10, and each
stat has its own mastery titles based on its value.
"""

from dataclasses import dataclass

STATS = ("STR", "END", "INT", "DIS")
STAT_NAMES = {"STR": "Strength", "END": "Endurance", "INT": "Intelligence", "DIS": "Discipline"}
STAT_SOURCES = {
    "STR": "lifting workouts",
    "END": "cardio sessions",
    "INT": "Focus sessions",
    "DIS": "days that pass your dailies",
}

BASE = 10.0  # an average human
GAIN = 0.1  # gain per session at BASE
DAILY_CAP = 0.3  # most a stat can grow in one day
IDLE_DAYS = 7  # days without activity before a stat starts slipping
DECAY_PER_DAY = 0.05

# Weekly workout rule
WEEKLY_WORKOUTS = 3
MISSED_WORKOUT_XP = 20

# Mastery: (value needed, title). Based on the stat value, not on session counts.
TIERS = {
    "STR": [(10, "Dad Bod"), (11, "Slim"), (13, "Fit"), (16, "Athletic"), (20, "Strong"), (25, "Titan")],
    "END": [
        (10, "Couch Potato"),
        (11, "Walker"),
        (13, "Jogger"),
        (16, "Runner"),
        (20, "Marathoner"),
        (25, "Iron Lungs"),
    ],
    "INT": [
        (10, "Curious"),
        (11, "Student"),
        (13, "Apprentice"),
        (16, "Scholar"),
        (20, "Sage"),
        (25, "Mastermind"),
    ],
    "DIS": [
        (10, "Drifter"),
        (11, "Steady"),
        (13, "Consistent"),
        (16, "Disciplined"),
        (20, "Unbreakable"),
        (25, "Monk"),
    ],
}


def gain(current: float) -> float:
    """One session's gain: 0.1 at 10, 0.05 at 20. Beginners grow fastest."""
    return GAIN * BASE / max(current, BASE)


def capped_gain(current: float, gained_today: float) -> float:
    """The gain, trimmed so a stat never grows more than DAILY_CAP in one day."""
    return max(0.0, min(gain(current), DAILY_CAP - gained_today))


def decay(current: float, idle_days: int) -> float:
    """How much a stat slips today (a positive number) after `idle_days` without activity."""
    if idle_days <= IDLE_DAYS or current <= BASE:
        return 0.0
    return min(DECAY_PER_DAY, current - BASE)


def missed_workouts(workouts_in_week: int) -> int:
    return max(0, WEEKLY_WORKOUTS - workouts_in_week)


@dataclass(frozen=True)
class Mastery:
    stat: str
    value: float
    tier: int  # 0 = first tier
    title: str
    next_title: str | None
    next_at: float | None
    progress: float  # 0..1 toward the next tier (1.0 at the top)

    @property
    def tiers_unlocked(self) -> int:
        return self.tier + 1


def mastery(stat: str, value: float) -> Mastery:
    tiers = TIERS[stat]
    idx = max(i for i, (need, _) in enumerate(tiers) if value >= need or i == 0)
    need, title = tiers[idx]
    if idx + 1 < len(tiers):
        next_at, next_title = tiers[idx + 1]
        progress = (value - need) / (next_at - need)
    else:
        next_at, next_title, progress = None, None, 1.0
    return Mastery(stat, value, idx, title, next_title, next_at, max(0.0, min(1.0, progress)))
