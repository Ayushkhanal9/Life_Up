"""Turn samples read live from HealthKit (on iPhone) into a HealthBatch.

The Dart side of the `flet-healthkit` extension sends a list of small dicts:

    {"type": "ACTIVE_ENERGY_BURNED", "start": 1764600000000, "end": ...,
     "value": 12.5, "unit": "KILOCALORIE", "source": "Ayush's Apple Watch", "uuid": "..."}

Workouts carry a "workout" dict instead of "value":

    {"type": "WORKOUT", ..., "workout": {"activity": "RUNNING", "energy": 310,
     "energy_unit": "KILOCALORIE", "distance": 5020, "distance_unit": "METER"}}

Same output shape as the export.zip and JSON readers, so the rest of the app doesn't care
where the data came from (the adapter pattern again).
"""

from collections import defaultdict
from datetime import date, datetime
from typing import Any

from life_up.health.records import (
    HealthBatch,
    ImportedEnergy,
    ImportedWeight,
    ImportedWorkout,
    to_kcal,
    to_km,
    to_lb,
)

# HealthKit unit names -> the short names our converters understand.
UNITS = {"KILOCALORIE": "kcal", "LARGE_CALORIE": "kcal", "KILOJOULE": "kj", "KILOGRAM": "kg",
         "POUND": "lb", "METER": "m", "MILE": "mi", "KILOMETER": "km"}  # fmt: skip


def _time(ms: int) -> datetime:
    """Milliseconds since 1970 -> local time without a time zone (how the database stores times)."""
    return datetime.fromtimestamp(ms / 1000)


def _unit(name: str | None) -> str | None:
    return UNITS.get(name or "", (name or "").lower() or None)


def nice_activity(name: str) -> str:
    """'TRADITIONAL_STRENGTH_TRAINING' -> 'Traditional Strength Training'."""
    return name.replace("_", " ").title()


def parse_samples(samples: list[dict[str, Any]]) -> HealthBatch:
    batch = HealthBatch()
    # Energy: iPhone and Watch can both count the same minutes, so add up each source
    # per day and keep the biggest source (same trick as the export.zip reader).
    energy: dict[str, dict[tuple[date, str], float]] = {
        "active": defaultdict(float),
        "basal": defaultdict(float),
    }
    weights: dict[date, tuple[datetime, float]] = {}

    for s in samples:
        kind = s.get("type")
        start = _time(s["start"])
        if kind == "WORKOUT":
            w = s.get("workout") or {}
            minutes = (s["end"] - s["start"]) / 60_000
            kcal = w.get("energy")
            dist = w.get("distance")
            activity = nice_activity(w.get("activity") or "Workout")
            batch.workouts.append(
                ImportedWorkout(
                    activity=activity,
                    start=start,
                    minutes=round(minutes, 1),
                    active_kcal=to_kcal(kcal, _unit(w.get("energy_unit"))) if kcal else None,
                    distance_km=round(to_km(dist, _unit(w.get("distance_unit"))), 2) if dist else None,
                    external_id=f"hk:{s.get('uuid') or activity + start.isoformat()}",
                )
            )
        elif kind in ("ACTIVE_ENERGY_BURNED", "BASAL_ENERGY_BURNED") and s.get("value") is not None:
            which = "active" if kind == "ACTIVE_ENERGY_BURNED" else "basal"
            energy[which][(start.date(), s.get("source") or "")] += to_kcal(s["value"], _unit(s.get("unit")))
        elif kind == "WEIGHT" and s.get("value") is not None:
            lb = to_lb(s["value"], _unit(s.get("unit")))
            if start.date() not in weights or start >= weights[start.date()][0]:
                weights[start.date()] = (start, lb)  # last weigh-in of the day wins

    def best_per_day(per_source: dict[tuple[date, str], float]) -> dict[date, float]:
        best: dict[date, float] = {}
        for (day, _source), kcal in per_source.items():
            best[day] = max(best.get(day, 0.0), kcal)
        return best

    active, basal = best_per_day(energy["active"]), best_per_day(energy["basal"])
    for day in sorted(set(active) | set(basal)):
        batch.energy.append(
            ImportedEnergy(
                day,
                round(active[day]) if day in active else None,
                round(basal[day]) if day in basal else None,
            )
        )
    batch.weights = [ImportedWeight(day, round(lb, 1)) for day, (_, lb) in sorted(weights.items())]
    return batch
