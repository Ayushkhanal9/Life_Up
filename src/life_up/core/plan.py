"""Ayush's training plan (rethought 2026-12-29): daily PT block and a routine for every day but Sunday.

Plain data, no database. The app loads it once into each save (see
LiftingService.ensure_plan); after that you can edit or delete routines freely.

The rule for picking moves: seated, lying down, or standing on both feet. No
kneeling, lunging, twisting or leaning over a bench. The gym's cable machine has no seat.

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
        ("Chest Press", 4, 10),
        ("Incline DB Press", 3, 10),
        ("Seated DB Shoulder Press", 3, 10),
        ("Cable Lateral Raise", 3, 15),
        ("Cable Triceps Pushdown", 3, 12),
    ),
    "Pull A": (
        ("Lat Pulldown", 4, 10),
        ("Standing Cable Row", 3, 12),
        ("Face Pulls", 3, 15),
        ("Seated DB Curl", 3, 10),
        ("Easy Bike (min)", 1, 20),  # finisher, a pace where you could still talk
    ),
    "Push B": (
        ("Barbell Bench Press", 4, 8),
        ("Seated DB Shoulder Press", 3, 10),
        ("Seated DB Lateral Raise", 3, 15),
        ("Tricep Machine", 3, 12),
    ),
    "Pull B": (
        ("Close-Grip Lat Pulldown", 4, 10),
        ("Standing Cable Row", 3, 12),
        ("Straight-Arm Cable Pulldown", 3, 12),
        ("Seated Hammer Curl", 3, 12),
        ("Cable Curl", 2, 15),
    ),
    # Wednesday. A steady ride instead of hard intervals, then core.
    "Conditioning": (
        ("Steady Bike (min)", 1, 25),
        ("Dead Bug (per side)", 3, 10),
        ("Pallof Press (per side)", 3, 10),
        ("Plank (sec)", 3, 30),
    ),
    # Saturday. Stretch times are a starting guess, change them in the editor.
    "Long Cardio": (
        ("Easy Bike (min)", 1, 40),
        ("Lying Hip Flexor Stretch (sec)", 2, 30),
        ("Lying Hamstring Stretch (sec)", 2, 30),
        ("Seated Upper Back Openers", 2, 10),
    ),
}

# Routines saved as a cardio workout (END) instead of lifting (STR) when finished.
ROUTINE_KIND: dict[str, str] = {"Conditioning": "cardio", "Long Cardio": "cardio"}

# Remembers that a save has this version of the plan. Saves from before it have the
# older "plan_v1"/"plan_v2" flags. Use a new key to hand out a new plan again.
PLAN_FLAG = "plan_v3"

# What each weekday is for (Monday = 0). Routine names match ROUTINES.
WEEK: tuple[tuple[str, str | None], ...] = (
    ("PT + Push A", "Push A"),
    ("PT + Pull A + 20 min easy bike", "Pull A"),
    ("PT + Conditioning (25 min steady bike + core)", "Conditioning"),
    ("PT + Push B", "Push B"),
    ("PT + Pull B", "Pull B"),
    ("PT + Long Cardio (40 min easy bike + mobility)", "Long Cardio"),
    ("PT only, rest, easy walk", None),
)


def today_plan(weekday: int) -> tuple[str, str | None]:
    """(what to do today, routine name or None) for a weekday number (Mon = 0)."""
    return WEEK[weekday % 7]
