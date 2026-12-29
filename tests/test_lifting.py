"""Gym log (v1.4): routines, logged sets, the overload hint, PRs and Apple Watch merging."""

from datetime import datetime, timedelta

import pytest

from life_up.core import lifting as rules
from life_up.core.notes import starter_note
from life_up.db.database import make_engine
from life_up.db.game import Game
from life_up.health.records import HealthBatch, ImportedWorkout


@pytest.fixture
def game():
    clock = lambda: datetime(2026, 12, 10, 18, 0)
    g = Game(make_engine(":memory:"), clock=clock)
    g.create_character("Ayush")
    return g


def ex_id(game, name):
    return {n: i for i, n in game.lifting.exercises()}[name]


def test_rules():
    assert rules.e1rm(100, 1) == 100
    assert rules.e1rm(150, 10) == pytest.approx(200)
    assert rules.suggest_weight([(135, 8), (135, 8), (135, 8)], 8) == 140
    assert rules.suggest_weight([(135, 8), (135, 7)], 8) == 135
    assert rules.suggest_weight([], 8) is None
    assert not rules.is_pr([(100, 5)], 0)  # first time isn't a PR
    assert rules.is_pr([(140, 8)], rules.e1rm(135, 8))
    assert rules.format_sets([(135, 8), (132.5, 6)]) == "135×8, 132.5×6"


def test_starter_exercises_and_custom(game):
    names = [n for _, n in game.lifting.exercises()]
    assert {"Bicep Curls", "Chest Press", "Matrix Leg Curl", "Tricep Machine", "Lat Pulldown"} <= set(names)
    a = game.lifting.add_exercise("Hip Thrust")
    assert game.lifting.add_exercise("hip thrust") == a  # no duplicates


def test_routine_plan_finish_and_progression(game):
    chest, lats = ex_id(game, "Chest Press"), ex_id(game, "Lat Pulldown")
    rid = game.lifting.save_routine("Push day", [(chest, 3, 8), (lats, 3, 10)])
    plan = game.lifting.plan(rid)
    assert [(p.exercise, p.sets, p.reps, p.suggested) for p in plan] == [
        ("Chest Press", 3, 8, None),
        ("Lat Pulldown", 3, 10, None),
    ]

    start = datetime(2026, 12, 10, 17, 0)
    first = game.lifting.finish(
        "Push day", start, start + timedelta(minutes=50),
        [(chest, 1, 135, 8), (chest, 2, 135, 8), (chest, 3, 135, 8), (lats, 1, 100, 10), (lats, 2, 100, 0)],
    )  # fmt: skip
    assert first.prs == [] and first.pr_xp == 0
    assert game.stats.values()["STR"] == 10.1  # it's a normal lifting workout too

    plan = game.lifting.plan(rid)
    assert plan[0].last_sets == [(135, 8), (135, 8), (135, 8)] and plan[0].suggested == 140
    assert plan[1].last_sets == [(100, 10)]  # the 0-rep set wasn't saved

    later = start + timedelta(days=2)
    second = game.lifting.finish("Push day", later, later + timedelta(minutes=45), [(chest, 1, 140, 8)])
    assert second.prs == ["Chest Press 140×8"] and second.pr_xp == 10
    hist = game.lifting.history(chest)
    assert [h[1] for h in hist] == [135, 140]
    assert [n for _, n in game.lifting.logged_exercises()] == ["Chest Press", "Lat Pulldown"]


def test_deleting_a_logged_workout_removes_sets_and_pr_xp(game):
    chest = ex_id(game, "Chest Press")
    t0 = datetime(2026, 12, 8, 17)
    game.lifting.finish("A", t0, t0 + timedelta(minutes=30), [(chest, 1, 100, 8)])
    xp_before = game.total_xp()
    t1 = datetime(2026, 12, 9, 17)
    rep = game.lifting.finish("B", t1, t1 + timedelta(minutes=30), [(chest, 1, 120, 8)])
    assert rep.pr_xp == 10
    game.fitness.delete_workout(rep.workout_id)
    assert game.total_xp() == xp_before
    assert game.lifting.last_sets(chest) == [(100, 8)]


def test_watch_strength_workout_merges_into_the_gym_log(game):
    chest = ex_id(game, "Chest Press")
    t0 = datetime(2026, 12, 10, 17, 0)
    game.lifting.finish("Push day", t0, t0 + timedelta(minutes=50), [(chest, 1, 135, 8)])
    watch = ImportedWorkout(
        activity="Traditional Strength Training", start=t0 + timedelta(minutes=3), minutes=48,
        active_kcal=310, distance_km=None, external_id="hk:W9",
    )  # fmt: skip
    report = game.fitness.import_health(HealthBatch(workouts=[watch], energy=[], weights=[]))
    assert report.workouts_added == 0
    (w,) = game.fitness.workouts(t0.date(), t0.date())
    assert w.active_kcal == 310


def test_no_overload_hint_for_bodyweight_or_timed():
    assert rules.suggest_weight([(0, 45), (0, 45)], 45) == 0.0


def test_timed_exercises():
    assert rules.timed_unit("Easy Cardio (min)") == "min"
    assert rules.timed_unit("Hip Flexor Stretch (sec)") == "sec"
    assert rules.timed_unit("Chest Press") is None
    assert rules.display_name("Hamstring Stretch (sec)") == "Hamstring Stretch"
    assert rules.display_name("Chest Press") == "Chest Press"
    assert rules.timed_unit("Bike Intervals (sec hard)") == "sec"
    assert rules.display_name("Bike Intervals (sec hard)") == "Bike Intervals (hard)"
    assert rules.timed_unit("Dead Bug (per side)") is None


def test_weight_wheel_choices():
    choices = rules.weight_choices()
    assert choices[:5] == [0, 1, 2, 2.5, 3]
    assert {12, 32.5, 135, 600} <= set(choices) and 31 not in choices
    assert 137 in rules.weight_choices(137)  # an odd weight you already use stays on the wheel


def test_count_choices_and_time_format():
    assert rules.count_choices(1, 5, 3) == [1, 2, 3, 4, 5]
    assert rules.count_choices(1, 3, 100) == [1, 2, 3, 100]
    assert rules.format_amount(12, None) == "12"
    assert rules.format_amount(45, "sec") == "45"
    assert rules.format_amount(90, "sec") == "1:30"
    assert rules.format_amount(90, "min") == "90"


def test_starter_weights():
    assert rules.starter_weight("Barbell Bench Press") == 45
    assert rules.starter_weight("Matrix Leg Curl") == 40  # not the 15 lb of an arm curl
    assert rules.starter_weight("Push-ups") == 0  # bodyweight
    assert rules.starter_weight("Zercher Thing") == rules.DEFAULT_STARTER_LB


def test_opening_weight_uses_history_first():
    last = [(135, 8), (130, 8)]
    assert [rules.opening_weight("Barbell Bench Press", last, i) for i in range(3)] == [135, 130, 130]
    assert rules.opening_weight("Barbell Bench Press", [], 0) == 45
    assert rules.opening_weight("Barbell Bench Press", [(0, 8)], 0) == 45  # saved empty last time
    assert rules.opening_weight("Push-ups", [(0, 15)], 0) == 0


def test_every_starter_weight_is_on_the_wheel():
    choices = set(rules.weight_choices())
    assert all(lb in choices for _, lb in rules.STARTER_WEIGHTS)


def test_starter_notes_match_by_name():
    assert "70°" in starter_note("Seated DB Shoulder Press")
    assert "middle of your chest" in starter_note("Chest Press")
    assert "past your hips" in starter_note("Cable Lateral Raise")
    assert "past your hips" not in starter_note("DB Lateral Raise")
    assert "Knee" in starter_note("Matrix Leg Curl")
    assert starter_note("Something New") == ""


def test_notes_are_editable_and_stick(game):
    lifting = game.lifting
    press = ex_id(game, "Chest Press")
    starter = lifting.note(press)
    assert starter == starter_note("Chest Press")

    lifting.set_note(press, "  Seat on 4  ")
    assert lifting.note(press) == "Seat on 4"
    routine = lifting.save_routine("Test", [(press, 3, 10)])
    assert lifting.plan(routine)[0].note == "Seat on 4"

    lifting.set_note(press, "")  # cleared on purpose: the starter doesn't come back
    assert lifting.note(press) == ""
    lifting.set_note(press, starter)
    assert lifting.note(press) == starter

    custom = lifting.add_exercise("Something New")
    assert lifting.note(custom) == ""
    lifting.set_note(custom, "Slow")
    assert lifting.note(custom) == "Slow"
