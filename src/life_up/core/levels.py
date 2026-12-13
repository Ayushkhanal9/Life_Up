"""Levels, ranks and hero stages, all worked out from total XP."""

from dataclasses import dataclass

MAX_LEVEL = 999


def xp_to_next(level: int) -> int:
    """XP needed to go from `level` to `level + 1`.

    A power curve: early levels are quick, later ones take longer.
    """
    if level < 1:
        raise ValueError("level starts at 1")
    return round(100 * level**1.5)


def total_xp_for_level(level: int) -> int:
    """Total XP you need to *reach* `level` (level 1 needs 0)."""
    return sum(xp_to_next(n) for n in range(1, level))


@dataclass(frozen=True)
class LevelInfo:
    level: int
    xp_into_level: int  # XP earned since this level started
    xp_needed: int  # XP this level needs in total to level up

    @property
    def progress(self) -> float:
        """How full the XP bar is, from 0.0 to 1.0."""
        return self.xp_into_level / self.xp_needed


def level_from_total_xp(total_xp: int) -> LevelInfo:
    """Turn a total XP number into a level plus progress in that level."""
    remaining = max(0, total_xp)  # the floor: you can't go below 0 XP
    level = 1
    while level < MAX_LEVEL and remaining >= xp_to_next(level):
        remaining -= xp_to_next(level)
        level += 1
    return LevelInfo(level=level, xp_into_level=remaining, xp_needed=xp_to_next(level))


# (name, first level) pairs, lowest first. Rank depends on level only.
RANKS: list[tuple[str, int]] = [
    ("Bronze", 1),
    ("Silver", 10),
    ("Gold", 20),
    ("Platinum", 30),
    ("Diamond", 40),
    ("Mythic", 50),
]

# Hero evolution stages: (name, first level). Same levels as RANKS, so every
# rank-up is also a transformation (v1.6).
STAGES: list[tuple[str, int]] = [
    ("Recruit", 1),
    ("Squire", 10),
    ("Adventurer", 20),
    ("Knight", 30),
    ("Champion", 40),
    ("Legend", 50),
]


def _tier_for_level(tiers: list[tuple[str, int]], level: int) -> int:
    """Index of the highest tier whose start level is <= `level`."""
    index = 0
    for i, (_name, start) in enumerate(tiers):
        if level >= start:
            index = i
    return index


def rank_for_level(level: int) -> str:
    return RANKS[_tier_for_level(RANKS, level)][0]


def stage_for_level(level: int) -> int:
    """Hero stage number, 1 (Recruit) to 6 (Legend)."""
    return _tier_for_level(STAGES, level) + 1


def stage_name(stage: int) -> str:
    return STAGES[stage - 1][0]
