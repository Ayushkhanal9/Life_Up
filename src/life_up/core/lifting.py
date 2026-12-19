"""Gym-log rules (v1.4): estimated 1-rep max, the +5 lb overload hint, and PRs.

Pure functions, no database. Weights are in pounds.
"""

import re

STARTER_EXERCISES = ("Bicep Curls", "Chest Press", "Matrix Leg Curl", "Tricep Machine", "Lat Pulldown")
WEIGHT_STEP_LB = 5  # how much the overload hint adds
REST_SECONDS = 90  # rest timer between sets
PR_XP = 10  # bonus per exercise that sets a personal record in a workout
PR_XP_CAP = 30  # most PR bonus from one workout


def e1rm(weight: float, reps: int) -> float:
    """Estimated one-rep max (Epley formula): weight x (1 + reps / 30)."""
    if reps <= 0 or weight <= 0:
        return 0.0
    if reps == 1:
        return float(weight)
    return weight * (1 + reps / 30)


def suggest_weight(last_sets: list[tuple[float, int]], target_reps: int) -> float | None:
    """Next weight to try: +5 lb if every set last time hit the target reps, else the same.

    `last_sets` is [(weight, reps), ...] from the previous time. None if never done.
    """
    if not last_sets:
        return None
    top = max(w for w, _ in last_sets)
    if top <= 0:  # bodyweight, timed or cardio move: nothing to add
        return 0.0
    if all(r >= target_reps for _, r in last_sets):
        return top + WEIGHT_STEP_LB
    return top


def best_e1rm(sets: list[tuple[float, int]]) -> float:
    return max((e1rm(w, r) for w, r in sets), default=0.0)


def is_pr(new_sets: list[tuple[float, int]], previous_best: float) -> bool:
    """A PR beats your best estimated 1RM ever. The very first time doesn't count."""
    return previous_best > 0 and best_e1rm(new_sets) > previous_best + 1e-9


def format_sets(sets: list[tuple[float, int]]) -> str:
    """[(135, 8), (135, 8)] -> '135×8, 135×8'."""
    return ", ".join(f"{w:g}×{r}" for w, r in sets)


_TIMED = re.compile(r"\((min|sec)\b\s*([^)]*)\)", re.IGNORECASE)


def timed_unit(name: str) -> str | None:
    """'Plank (sec)' -> 'sec', 'Easy Cardio (min)' -> 'min', 'Bench Press' -> None.

    Timed moves have no weight: the one number you log is the time."""
    m = _TIMED.search(name)
    return m.group(1).lower() if m else None


def display_name(name: str) -> str:
    """The name without its time tag: 'Plank (sec)' -> 'Plank', 'Bike (sec hard)' -> 'Bike (hard)'."""

    def keep_rest(m: re.Match) -> str:
        return f"({m.group(2).strip()})" if m.group(2).strip() else ""

    return re.sub(r"\s+", " ", _TIMED.sub(keep_rest, name)).strip()
