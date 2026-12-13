"""Ayush's training plan (v1.7): daily PT block and a routine for every day but Sunday.

Plain data, no database. The app loads it once into a new save (see
LiftingService.ensure_plan); after that you can edit or delete routines freely.

Rep ranges like "6-8" are stored as the TOP of the range: the overload hint
only suggests +5 lb once every set reaches it (double progression).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PtStep:
    name: str
    sets: int | None
    reps: int | None
    note: str = ""  # shown under the name, e.g. "10 sec holds"


# Every day: 5 min easy bike, then this block (it doubles as the warm-up).
PT_BLOCK: tuple[PtStep, ...] = (
    PtStep("Knee up on stairs", 3, 10),
    PtStep("Stair heel stretch + quad stretch", 2, None, "2 each"),
    PtStep("Bodyweight squats", 3, 10),
    PtStep("High knee series (left/right/back)", 6, 10),
    PtStep("Matrix leg curls", 3, 12),
    PtStep("Leg raises", 3, 10),
    PtStep("Heel slides", 3, 10),
    PtStep("Single leg knee up + knee bend", 1, 10, "10 sec holds"),
    PtStep("Glute bridges", 3, 10),
)

# (exercise, sets, reps). Reps = top of the range from the plan.
ROUTINES: dict[str, tuple[tuple[str, int, int], ...]] = {
    "Push A": (
        ("Barbell Bench Press", 4, 8),
        ("Seated DB Shoulder Press", 3, 10),
        ("Chest Press", 3, 12),
        ("Cable Lateral Raise", 4, 15),
        ("Cable Triceps Pushdown", 3, 12),
        ("Overhead Cable Triceps Extension", 2, 15),
    ),
    "Pull A": (
        ("Lat Pulldown", 4, 10),
        ("Chest-Supported DB Row", 3, 10),
        ("Seated Cable Row", 3, 12),
        ("Face Pulls", 3, 15),
        ("DB Curl", 3, 10),
        ("Hammer Curl", 2, 12),
        ("Steady Bike (min)", 1, 20),  # finisher, a pace where you could still talk
    ),
    "Push B": (
        ("Incline DB Press", 4, 10),
        ("Seated Arnold Press", 3, 10),
        ("Cable Chest Fly", 3, 15),
        ("DB Lateral Raise", 3, 15),
        ("Push-ups", 2, 15),
        ("DB Skull Crushers", 3, 12),
    ),
    "Pull B": (
        ("Close-Grip Lat Pulldown", 4, 10),
        ("TRX Row", 3, 12),
        ("Single-Arm Cable Row", 3, 10),
        ("Straight-Arm Cable Pulldown", 3, 12),
        ("Reverse Cable Fly", 3, 15),
        ("Incline DB Curl", 3, 10),
        ("Cable Curl", 2, 15),
    ),
    # Wednesday. Bike intervals: 8 rounds of 30 s hard (90 s easy between), then easy bike.
    # Core circuit, 3 rounds. Leave weight at 0 for bodyweight moves.
    "Conditioning": (
        ("Bike Intervals (sec hard)", 8, 30),
        ("Easy Bike (min)", 1, 5),
        ("Dead Bug (per side)", 3, 10),
        ("Pallof Press (per side)", 3, 10),
        ("Cable Crunch", 3, 15),
        ("Plank (sec)", 3, 45),
    ),
    # Saturday. Bike first; elliptical or stair climber only if PT says yes.
    # Stretch times are a starting guess, change them in the editor.
    "Long Cardio": (
        ("Easy Cardio (min)", 1, 40),
        ("Hip Flexor Stretch (sec)", 2, 30),
        ("Hamstring Stretch (sec)", 2, 30),
        ("Thoracic Openers", 2, 10),
        ("Child's Pose (sec)", 1, 60),
    ),
}

# Routines saved as a cardio workout (END) instead of lifting (STR) when finished.
ROUTINE_KIND: dict[str, str] = {"Conditioning": "cardio", "Long Cardio": "cardio"}

# Routines are added to a save in batches; each batch runs once (a flag remembers it).
ROUTINE_BATCHES: dict[str, tuple[str, ...]] = {
    "plan_v1": ("Push A", "Pull A", "Push B", "Pull B"),
    "plan_v2": ("Conditioning", "Long Cardio"),
}

# Exercises a batch appends to a routine an older batch already saved (skipped if present).
ROUTINE_ADDITIONS: dict[str, dict[str, tuple[tuple[str, int, int], ...]]] = {
    "plan_v2": {"Pull A": (("Steady Bike (min)", 1, 20),)},
}

# What each weekday is for (Monday = 0). Routine names match ROUTINES.
WEEK: tuple[tuple[str, str | None], ...] = (
    ("PT + Push A", "Push A"),
    ("PT + Pull A + 20 min easy bike", "Pull A"),
    ("PT + Conditioning (bike intervals + core)", "Conditioning"),
    ("PT + Push B", "Push B"),
    ("PT + Pull B", "Pull B"),
    ("PT + Long Cardio (40 min easy + mobility)", "Long Cardio"),
    ("PT only, rest, easy walk", None),
)


def today_plan(weekday: int) -> tuple[str, str | None]:
    """(what to do today, routine name or None) for a weekday number (Mon = 0)."""
    return WEEK[weekday % 7]
