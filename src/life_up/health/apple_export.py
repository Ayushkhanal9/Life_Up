"""Read the export from iPhone Health (Profile picture > Export All Health Data).

The export.xml inside can be hundreds of MB, so it is read as a stream with
`iterparse`: each element is handled and thrown away, never loading the whole
file into memory.
"""

import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import IO
from xml.etree.ElementTree import iterparse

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

ACTIVE = "HKQuantityTypeIdentifierActiveEnergyBurned"
BASAL = "HKQuantityTypeIdentifierBasalEnergyBurned"
WEIGHT = "HKQuantityTypeIdentifierBodyMass"
DISTANCES = (
    "HKQuantityTypeIdentifierDistanceWalkingRunning",
    "HKQuantityTypeIdentifierDistanceCycling",
    "HKQuantityTypeIdentifierDistanceSwimming",
)


def read_export(path: Path, since: date | None = None) -> HealthBatch:
    """Read export.zip (or an unzipped export.xml). Only data on/after `since` is kept."""
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            name = next(n for n in zf.namelist() if n.endswith("export.xml") and "cda" not in n.lower())
            with zf.open(name) as f:
                return parse_export_xml(f, since)
    with path.open("rb") as f:
        return parse_export_xml(f, since)


def parse_export_xml(stream: IO[bytes], since: date | None = None) -> HealthBatch:
    batch = HealthBatch()
    # energy[kind][day][source] = kcal. Watch and iPhone both log energy, so we keep
    # each source apart and take the biggest per day instead of double counting.
    energy: dict[str, dict[date, dict[str, float]]] = {
        ACTIVE: defaultdict(lambda: defaultdict(float)),
        BASAL: defaultdict(lambda: defaultdict(float)),
    }
    weights: dict[date, tuple[datetime, float]] = {}

    context = iterparse(stream, events=("start", "end"))
    _, root = next(context)  # the <HealthData> root, cleared as we go to save memory
    for event, elem in context:
        if event != "end":
            continue
        if elem.tag == "Record":
            kind = elem.get("type")
            if kind in (ACTIVE, BASAL, WEIGHT):
                start = parse_time(elem.get("startDate"))
                if since is None or start.date() >= since:
                    value = float(elem.get("value", 0) or 0)
                    if kind == WEIGHT:
                        old = weights.get(start.date())
                        if old is None or start >= old[0]:  # keep the last weigh-in of the day
                            weights[start.date()] = (start, to_lb(value, elem.get("unit")))
                    else:
                        energy[kind][start.date()][elem.get("sourceName", "?")] += to_kcal(
                            value, elem.get("unit")
                        )
            root.clear()
        elif elem.tag == "Workout":
            workout = _workout(elem)
            if since is None or workout.start.date() >= since:
                batch.workouts.append(workout)
            root.clear()

    days = set(energy[ACTIVE]) | set(energy[BASAL])
    for day in sorted(days):
        active = max(energy[ACTIVE][day].values(), default=None) if day in energy[ACTIVE] else None
        basal = max(energy[BASAL][day].values(), default=None) if day in energy[BASAL] else None
        batch.energy.append(ImportedEnergy(day=day, active_kcal=active, basal_kcal=basal))
    batch.weights = [ImportedWeight(day=d, lb=round(lb, 1)) for d, (_, lb) in sorted(weights.items())]
    return batch


def _workout(elem) -> ImportedWorkout:
    activity = elem.get("workoutActivityType", "Workout")
    start = parse_time(elem.get("startDate"))
    end = parse_time(elem.get("endDate")) if elem.get("endDate") else None
    minutes = float(elem.get("duration", 0) or 0)
    if elem.get("durationUnit", "min") == "s":
        minutes /= 60
    if not minutes and end:
        minutes = (end - start).total_seconds() / 60

    kcal = float(elem.get("totalEnergyBurned")) if elem.get("totalEnergyBurned") else None
    km = (
        to_km(float(elem.get("totalDistance")), elem.get("totalDistanceUnit"))
        if elem.get("totalDistance")
        else None
    )
    for stat in elem.findall("WorkoutStatistics"):  # newer exports put totals here
        if stat.get("type") == ACTIVE and stat.get("sum"):
            kcal = to_kcal(float(stat.get("sum")), stat.get("unit"))
        elif stat.get("type") in DISTANCES and stat.get("sum"):
            km = to_km(float(stat.get("sum")), stat.get("unit"))
    return ImportedWorkout(
        activity=activity,
        start=start,
        minutes=round(minutes, 1),
        active_kcal=round(kcal) if kcal else None,
        distance_km=round(km, 2) if km else None,
        external_id=f"apple:{activity}:{elem.get('startDate')}",
    )
