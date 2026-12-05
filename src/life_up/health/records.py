"""The common shape every health importer produces."""

from dataclasses import dataclass, field
from datetime import date, datetime

KG_TO_LB = 2.20462
KJ_TO_KCAL = 1 / 4.184


@dataclass
class ImportedWorkout:
    activity: str
    start: datetime  # local time, no timezone
    minutes: float
    active_kcal: float | None = None
    distance_km: float | None = None
    external_id: str | None = None


@dataclass
class ImportedEnergy:
    day: date
    active_kcal: float | None = None
    basal_kcal: float | None = None


@dataclass
class ImportedWeight:
    day: date
    lb: float


@dataclass
class HealthBatch:
    workouts: list[ImportedWorkout] = field(default_factory=list)
    energy: list[ImportedEnergy] = field(default_factory=list)
    weights: list[ImportedWeight] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.workouts) + len(self.energy) + len(self.weights)


def parse_time(text: str) -> datetime:
    """Read Apple-style times ('2026-12-01 07:00:00 -0500') or ISO ones, as local naive time."""
    text = text.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S %z", "%Y-%m-%d %H:%M:%S"):
        try:
            parsed = datetime.strptime(text, fmt)
            break
        except ValueError:
            continue
    else:
        parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)  # convert to this computer's time zone
    return parsed


def to_kcal(value: float, unit: str | None) -> float:
    return value * KJ_TO_KCAL if unit and unit.lower() == "kj" else value


def to_lb(value: float, unit: str | None) -> float:
    return value * KG_TO_LB if unit and unit.lower() == "kg" else value


def to_km(value: float, unit: str | None) -> float:
    unit = (unit or "km").lower()
    if unit in ("mi", "mile", "miles"):
        return value * 1.60934
    if unit == "m":
        return value / 1000
    return value
