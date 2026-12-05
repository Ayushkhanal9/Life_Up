"""Read health JSON files dropped into the sync folder.

Two layouts are understood:

1. **Health Auto Export** (iPhone app): {"data": {"metrics": [...], "workouts": [...]}}
2. **Life Up's own simple format**, easy to build with an iOS Shortcut:
   {"workouts": [{"activity": "Running", "start": "2026-12-01 07:00:00 -0500",
                  "minutes": 30, "active_kcal": 300}],
    "energy":   [{"date": "2026-12-01", "active_kcal": 520, "basal_kcal": 1750}],
    "weight":   [{"date": "2026-12-01", "lb": 172.4}]}
"""

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from life_up.health.records import (
    HealthBatch,
    ImportedEnergy,
    ImportedWeight,
    ImportedWorkout,
    parse_time,
    to_kcal,
    to_km,
    to_lb,
)

ACTIVE_NAMES = {"active_energy", "active_energy_burned"}
BASAL_NAMES = {"basal_energy_burned", "resting_energy", "basal_energy"}
WEIGHT_NAMES = {"weight_body_mass", "body_mass", "weight"}


def read_json(path: Path) -> HealthBatch:
    return parse_json(json.loads(Path(path).read_text()))


def parse_json(doc: dict) -> HealthBatch:
    if isinstance(doc.get("data"), dict):
        return _health_auto_export(doc["data"])
    return _life_up_format(doc)


def _qty(obj) -> tuple[float | None, str | None]:
    """Values come as a number or as {"qty": 12, "units": "kcal"}."""
    if obj is None:
        return None, None
    if isinstance(obj, dict):
        q = obj.get("qty")
        return (float(q) if q is not None else None), obj.get("units")
    return float(obj), None


def _health_auto_export(data: dict) -> HealthBatch:
    batch = HealthBatch()
    active: dict[date, float] = defaultdict(float)
    basal: dict[date, float] = defaultdict(float)
    for metric in data.get("metrics", []):
        name, unit = metric.get("name", "").lower(), metric.get("units")
        for point in metric.get("data", []):
            if point.get("qty") is None or not point.get("date"):
                continue
            when = parse_time(point["date"])
            value = float(point["qty"])
            if name in ACTIVE_NAMES:
                active[when.date()] += to_kcal(value, unit)
            elif name in BASAL_NAMES:
                basal[when.date()] += to_kcal(value, unit)
            elif name in WEIGHT_NAMES:
                batch.weights.append(ImportedWeight(day=when.date(), lb=round(to_lb(value, unit), 1)))
    for day in sorted(set(active) | set(basal)):
        batch.energy.append(ImportedEnergy(day=day, active_kcal=active.get(day), basal_kcal=basal.get(day)))

    for w in data.get("workouts", []):
        start = parse_time(w["start"])
        end = parse_time(w["end"]) if w.get("end") else None
        if end:
            minutes = (end - start).total_seconds() / 60
        else:
            duration, _ = _qty(w.get("duration"))
            minutes = (duration or 0) / 60 if (duration or 0) > 600 else (duration or 0)  # seconds or minutes
        kcal, kcal_unit = _qty(w.get("activeEnergyBurned") or w.get("activeEnergy"))
        km, km_unit = _qty(w.get("distance"))
        name = w.get("name", "Workout")
        batch.workouts.append(
            ImportedWorkout(
                activity=name,
                start=start,
                minutes=round(minutes, 1),
                active_kcal=round(to_kcal(kcal, kcal_unit)) if kcal else None,
                distance_km=round(to_km(km, km_unit), 2) if km else None,
                external_id=f"hae:{w.get('id') or name + ':' + w['start']}",
            )
        )
    return batch


def _life_up_format(doc: dict) -> HealthBatch:
    batch = HealthBatch()
    for w in doc.get("workouts", []):
        start = parse_time(w["start"])
        batch.workouts.append(
            ImportedWorkout(
                activity=w.get("activity", "Workout"),
                start=start,
                minutes=float(w.get("minutes", 0)),
                active_kcal=w.get("active_kcal"),
                distance_km=w.get("distance_km"),
                external_id=w.get("id") or f"lifeup:{w.get('activity', 'Workout')}:{start.isoformat()}",
            )
        )
    for e in doc.get("energy", []):
        batch.energy.append(
            ImportedEnergy(
                day=date.fromisoformat(e["date"][:10]),
                active_kcal=e.get("active_kcal"),
                basal_kcal=e.get("basal_kcal"),
            )
        )
    for e in doc.get("weight", []):
        lb = e["lb"] if "lb" in e else to_lb(float(e["kg"]), "kg")
        batch.weights.append(ImportedWeight(day=date.fromisoformat(e["date"][:10]), lb=round(float(lb), 1)))
    return batch
