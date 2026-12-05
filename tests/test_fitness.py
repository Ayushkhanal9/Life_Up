import json
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from life_up.core.fitness import classify, day_kind, fitness_xp, pretty_activity
from life_up.db.database import make_engine
from life_up.db.game import Game
from life_up.health.apple_export import read_export
from life_up.health.json_feed import parse_json

DATA = Path(__file__).parent / "data"


# ---------- pure rules ----------


@pytest.mark.parametrize(
    "name,kind",
    [
        ("HKWorkoutActivityTypeRunning", "cardio"),
        ("Outdoor Walk", "cardio"),
        ("HKWorkoutActivityTypeTraditionalStrengthTraining", "lifting"),
        ("Functional Strength Training", "lifting"),
        ("HKWorkoutActivityTypeYoga", "other"),
    ],
)
def test_classify(name, kind):
    assert classify(name) == kind


def test_pretty_activity():
    assert (
        pretty_activity("HKWorkoutActivityTypeTraditionalStrengthTraining") == "Traditional Strength Training"
    )
    assert pretty_activity("Outdoor Run") == "Outdoor Run"


def test_fitness_xp_caps():
    assert fitness_xp(30, 250, 2) == 30 + 20 + 20
    assert fitness_xp(500, 5000, 20) == 120 + 50 + 40


def test_day_kind():
    assert day_kind({"cardio", "lifting"}) == "both"
    assert day_kind({"lifting"}) == "lifting"
    assert day_kind(set()) is None


# ---------- importers ----------


def test_apple_export_xml(tmp_path):
    batch = read_export(DATA / "export.xml", since=date(2026, 1, 1))
    assert len(batch.workouts) == 2
    run = batch.workouts[0]
    assert run.minutes == 32.5 and run.active_kcal == 310 and run.distance_km == pytest.approx(4.99, 0.01)
    assert batch.workouts[1].active_kcal == 200  # older-style totalEnergyBurned attribute
    (day,) = [e for e in batch.energy if e.day == run.start.date()]
    assert day.active_kcal == 550  # watch only; the iPhone's 120 isn't added on top
    assert day.basal_kcal == 1750
    assert batch.weights[0].lb == pytest.approx(176.4, 0.1)  # 80 kg
    assert all(e.day >= date(2026, 1, 1) for e in batch.energy)  # 2025 record skipped


def test_apple_export_zip(tmp_path):
    z = tmp_path / "export.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(DATA / "export.xml", "apple_health_export/export.xml")
    assert len(read_export(z).workouts) == 2


def test_health_auto_export_json():
    doc = {
        "data": {
            "metrics": [
                {
                    "name": "active_energy",
                    "units": "kcal",
                    "data": [{"date": "2026-12-01 00:00:00 -0500", "qty": 480}],
                },
                {
                    "name": "basal_energy_burned",
                    "units": "kJ",
                    "data": [{"date": "2026-12-01 00:00:00 -0500", "qty": 4184 * 1.7}],
                },
                {
                    "name": "weight_body_mass",
                    "units": "lb",
                    "data": [{"date": "2026-12-01 07:00:00 -0500", "qty": 171}],
                },
            ],
            "workouts": [
                {
                    "id": "abc",
                    "name": "Traditional Strength Training",
                    "start": "2026-12-01 18:00:00 -0500",
                    "end": "2026-12-01 18:50:00 -0500",
                    "activeEnergyBurned": {"qty": 220, "units": "kcal"},
                }
            ],
        }
    }
    batch = parse_json(doc)
    assert batch.energy[0].active_kcal == 480 and round(batch.energy[0].basal_kcal) == 1700
    assert batch.weights[0].lb == 171
    assert batch.workouts[0].minutes == 50 and batch.workouts[0].external_id == "hae:abc"


def test_life_up_json():
    doc = {
        "workouts": [{"activity": "Running", "start": "2026-12-01T07:00:00", "minutes": 20}],
        "energy": [{"date": "2026-12-01", "active_kcal": 300, "basal_kcal": 1600}],
        "weight": [{"date": "2026-12-01", "kg": 75}],
    }
    batch = parse_json(json.loads(json.dumps(doc)))
    assert batch.workouts[0].minutes == 20
    assert batch.weights[0].lb == pytest.approx(165.3, 0.1)


# ---------- the service ----------


@pytest.fixture
def game():
    clock = {"now": datetime(2026, 12, 1, 20, 0)}
    g = Game(make_engine(":memory:"), clock=lambda: clock["now"])
    g.create_character("Ayush")
    g.clock = clock
    return g


def test_manual_workout_gives_capped_xp(game):
    game.fitness.add_workout("Running", "cardio", 30)
    assert game.total_xp() == 30
    game.fitness.add_workout("Lifting", "lifting", 200)
    assert game.total_xp() == 120  # capped at 120 a day
    cal = game.fitness.calendar_month(2026, 12)
    assert cal[date(2026, 12, 1)].kind == "both"


def test_delete_workout_takes_xp_back(game):
    wid = game.fitness.add_workout("Running", "cardio", 30)
    game.fitness.delete_workout(wid)
    assert game.total_xp() == 0


def test_pt_and_energy_xp(game):
    game.fitness.add_pt("Clamshells", 3, 15)
    game.fitness.add_pt("Bridges", 3, 12)
    game.fitness.set_energy(active=420, basal=1700)
    assert game.total_xp() == 20 + 40
    assert game.fitness.pt_favourites()[0] in ("Clamshells", "Bridges")
    assert game.fitness.energy(1)[0].total == 2120


def test_import_is_idempotent_and_skips_old_days(game):
    batch = read_export(DATA / "export.xml")
    first = game.fitness.import_health(batch)
    assert first.workouts_added == 2
    xp_after_first = game.total_xp()
    # 77.5 min of workouts (77) + 550 kcal (50), both on 2026-12-01 which is "today"
    assert xp_after_first == 77 + 50
    again = game.fitness.import_health(batch)
    assert again.workouts_added == 0 and again.xp_change == 0
    assert game.total_xp() == xp_after_first
    # the 2025 calories exist but gave no XP (before the hero was created)
    assert game.fitness.weights(400)[0][1] == pytest.approx(176.4, 0.1)


def test_weight_tracking(game):
    game.fitness.set_weight(172.5)
    game.clock["now"] += timedelta(days=1)
    game.fitness.set_weight(172.0)
    assert [w for _, w in game.fitness.weights()] == [172.5, 172.0]


def test_last_import_day_starts_a_bit_before_newest_apple_data():
    from datetime import date

    from life_up.db.database import make_engine
    from life_up.db.game import Game
    from life_up.health.records import HealthBatch, ImportedEnergy

    game = Game(make_engine(":memory:"))
    assert game.fitness.last_import_day() is None
    game.fitness.import_health(HealthBatch(energy=[ImportedEnergy(date(2026, 11, 20), 500, 1700)]))
    assert game.fitness.last_import_day() == date(2026, 11, 17)
