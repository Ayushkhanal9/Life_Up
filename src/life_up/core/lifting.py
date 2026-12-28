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


# Light first-time weights in lb, a safe place to start and adjust from. Dumbbell
# moves are per dumbbell, 0 means bodyweight. The first words found in the name win,
# so specific moves come before general ones ("lateral raise" before "raise").
STARTER_WEIGHTS: tuple[tuple[str, float], ...] = (
    # bodyweight and core
    ("dead bug", 0), ("push-up", 0), ("push up", 0), ("pushup", 0), ("pull-up", 0), ("pull up", 0),
    ("pullup", 0), ("chin-up", 0), ("chin up", 0), ("dip", 0), ("trx", 0), ("plank", 0), ("opener", 0),
    ("stretch", 0), ("sit-up", 0), ("bodyweight", 0),
    ("cable crunch", 30), ("crunch", 0), ("pallof", 10),
    # push
    ("barbell bench", 45), ("bench press", 45), ("incline db press", 20), ("db press", 20),
    ("arnold", 15), ("db shoulder press", 15), ("overhead press", 45), ("shoulder press", 20),
    ("chest press", 40), ("cable chest fly", 10), ("fly", 10), ("cable lateral raise", 5),
    ("lateral raise", 5), ("overhead cable triceps", 20), ("pushdown", 25), ("skull crusher", 10),
    ("tricep", 25),
    # pull
    ("straight-arm", 25), ("pulldown", 50), ("chest-supported", 20), ("single-arm cable row", 20),
    ("db row", 20), ("row", 40), ("face pull", 20), ("leg curl", 40), ("incline db curl", 10),
    ("hammer curl", 15), ("cable curl", 20), ("curl", 15),
    # legs
    ("goblet", 20), ("leg press", 90), ("leg extension", 40), ("hip thrust", 45), ("romanian", 45),
    ("deadlift", 95), ("squat", 45), ("lunge", 10), ("calf raise", 45),
    # anything else, by equipment
    ("barbell", 45), ("machine", 30), ("cable", 15), ("raise", 5), ("press", 20),
)  # fmt: skip
DEFAULT_STARTER_LB = 10


def starter_weight(exercise: str) -> float:
    """A reasonable weight for someone doing this exercise for the first time."""
    name = exercise.lower()
    return next((lb for words, lb in STARTER_WEIGHTS if words in name), DEFAULT_STARTER_LB)


def opening_weight(exercise: str, last_sets: list[tuple[float, int]], set_index: int) -> float:
    """The weight a set starts on: what you lifted last time, else the starter weight.

    An extra set copies the last one you did. Old sets saved with no weight (0) don't
    count as history, so the box never opens empty.
    """
    used = [w for w, _ in last_sets if w > 0]
    if not used:
        return starter_weight(exercise)
    if set_index < len(last_sets) and last_sets[set_index][0] > 0:
        return last_sets[set_index][0]
    return used[-1]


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


# ---------- wheel choices (v2.2) ----------

SMALL_WEIGHT_LB = 30  # below this the weight wheel has every pound (dumbbells), above it 2.5 lb steps
MAX_WEIGHT_LB = 600


def weight_choices(current: float = 0) -> list[float]:
    """Weights on the scroll wheel: 0, 1, 2, 2.5, 3 ... 30, 32.5, 35 ... 600.

    An odd weight you already use (say 137) is slotted in, so opening the wheel never changes it."""
    ones = {float(w) for w in range(SMALL_WEIGHT_LB + 1)}
    steps = {i * 2.5 for i in range(int(MAX_WEIGHT_LB / 2.5) + 1)}
    return sorted(ones | steps | {float(current)})


def count_choices(low: int, high: int, current: int) -> list[int]:
    """Whole numbers low..high, plus the current one if it falls outside."""
    return sorted({*range(low, high + 1), current})


def format_amount(amount: float, unit: str | None) -> str:
    """How a number looks in its box: '10', '132.5', and for seconds '45' or '1:30'."""
    if unit == "sec" and amount >= 60:
        return f"{amount // 60}:{amount % 60:02d}"
    return f"{amount:g}"
