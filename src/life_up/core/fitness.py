"""Fitness rules: what counts as cardio or lifting, and how much XP training gives.

Pure functions, no database, so they are easy to test.
"""

import itertools

CARDIO, LIFTING, OTHER = "cardio", "lifting", "other"
KINDS = (CARDIO, LIFTING, OTHER)

# Words that show up in Apple workout names, e.g. "HKWorkoutActivityTypeRunning",
# "Outdoor Run" or "Traditional Strength Training".
_LIFTING_WORDS = ("strength", "weight", "lift", "core training", "crossfit", "cross training", "functional")
_CARDIO_WORDS = (
    "run",
    "walk",
    "cycl",
    "bik",
    "swim",
    "row",
    "elliptical",
    "stair",
    "hiit",
    "high intensity",
    "cardio",
    "jump",
    "hik",
    "dance",
    "boxing",
    "kickbox",
    "tennis",
    "basketball",
    "soccer",
    "football",
    "badminton",
    "climb",
    "skat",
    "ski",
    "mixed",
)

# XP rules (from DESIGN.md section 4.1, tunable)
WORKOUT_XP_PER_MIN = 1
WORKOUT_XP_DAILY_CAP = 120
ENERGY_XP_PER_100_KCAL = 10
ENERGY_XP_DAILY_CAP = 50
PT_XP_PER_EXERCISE = 10
PT_XP_DAILY_CAP = 40


def classify(activity: str) -> str:
    """Sort an activity name into cardio, lifting or other."""
    name = activity.lower().replace("hkworkoutactivitytype", "")
    # Split CamelCase leftovers like "TraditionalStrengthTraining".
    spaced = "".join(
        " " + c.lower() if c.isupper() else c for c in activity.replace("HKWorkoutActivityType", "")
    )
    for text in (name, spaced):
        if any(w in text for w in _LIFTING_WORDS):
            return LIFTING
    for text in (name, spaced):
        if any(w in text for w in _CARDIO_WORDS):
            return CARDIO
    return OTHER


def pretty_activity(activity: str) -> str:
    """'HKWorkoutActivityTypeTraditionalStrengthTraining' -> 'Traditional Strength Training'."""
    raw = activity.replace("HKWorkoutActivityType", "")
    if " " in raw or not raw:
        return raw or "Workout"
    out = raw[0]
    for prev, c in itertools.pairwise(raw):
        out += (" " + c) if c.isupper() and not prev.isupper() else c
    return out


def fitness_xp(workout_minutes: float, active_kcal: float, pt_exercises: int) -> int:
    """All the XP one day of training is worth, with each source capped."""
    workout = min(WORKOUT_XP_DAILY_CAP, int(workout_minutes) * WORKOUT_XP_PER_MIN)
    energy = min(ENERGY_XP_DAILY_CAP, int(active_kcal // 100) * ENERGY_XP_PER_100_KCAL)
    pt = min(PT_XP_DAILY_CAP, pt_exercises * PT_XP_PER_EXERCISE)
    return workout + energy + pt


def day_kind(kinds: set[str]) -> str | None:
    """What colour a calendar day gets: 'both', 'cardio', 'lifting', 'other' or None."""
    if CARDIO in kinds and LIFTING in kinds:
        return "both"
    for k in (LIFTING, CARDIO, OTHER):
        if k in kinds:
            return k
    return None
