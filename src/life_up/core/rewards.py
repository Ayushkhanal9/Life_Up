"""How much XP each kind of activity gives."""

DIFFICULTIES = ("easy", "medium", "hard")

DAILY_BASE_XP = 10
DAILY_STREAK_BONUS_PER_DAY = 0.05  # +5% per streak day...
DAILY_STREAK_BONUS_CAP = 0.50  # ...up to +50%

TODO_BASE_XP = 25
TODO_MULTIPLIER = {"easy": 1, "medium": 2, "hard": 3}

QUEST_BASE_XP = 250
QUEST_MULTIPLIER = {"easy": 1, "medium": 2, "hard": 4}


def daily_xp(streak_days: int) -> int:
    """XP for one daily todo, with the streak bonus on top."""
    bonus = min(streak_days * DAILY_STREAK_BONUS_PER_DAY, DAILY_STREAK_BONUS_CAP)
    return round(DAILY_BASE_XP * (1 + bonus))


def todo_xp(difficulty: str) -> int:
    return TODO_BASE_XP * TODO_MULTIPLIER[difficulty]


def quest_xp(difficulty: str) -> int:
    return QUEST_BASE_XP * QUEST_MULTIPLIER[difficulty]
