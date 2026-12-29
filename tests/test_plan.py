"""The built-in training plan: PT block, Push/Pull A/B routines, loaded once."""

from datetime import datetime

from life_up.core import plan
from life_up.core.notes import starter_note
from life_up.db.database import make_engine
from life_up.db.game import Game


def make_game():
    return Game(make_engine(":memory:"), clock=lambda: datetime(2026, 12, 14, 9))


def test_plan_data():
    assert len(plan.PT_BLOCK) == 9
    assert set(plan.ROUTINES) == {"Push A", "Pull A", "Push B", "Pull B", "Conditioning", "Long Cardio"}
    assert plan.today_plan(0) == ("PT + Push A", "Push A")  # Monday
    assert plan.today_plan(6)[1] is None  # Sunday: rest
    # every day but Sunday has a routine
    assert [routine is not None for _t, routine in plan.WEEK] == [True] * 6 + [False]
    for _text, routine in plan.WEEK:
        assert routine is None or routine in plan.ROUTINES


def test_ensure_plan_loads_once_and_respects_deletes():
    game = make_game()
    assert game.lifting.ensure_plan() is True
    names = {r.name for r in game.lifting.routines()}
    assert names == {"Push A", "Pull A", "Push B", "Pull B", "Conditioning", "Long Cardio"}
    push_a = next(r for r in game.lifting.routines() if r.name == "Push A")
    first = push_a.items[0]
    assert (first.exercise, first.sets, first.reps) == ("Chest Press", 4, 10)
    # Chest Press is the existing starter exercise, not a duplicate.
    assert sum(1 for _i, n in game.lifting.exercises() if n.lower() == "chest press") == 1

    game.lifting.delete_routine(push_a.id)
    assert game.lifting.ensure_plan() is False
    assert "Push A" not in {r.name for r in game.lifting.routines()}


def test_plan_leaves_out_ruled_out_moves():
    names = {ex for items in plan.ROUTINES.values() for ex, _s, _r in items}
    assert not names & {"Chest-Supported DB Row", "Seated Cable Row", "Cable Crunch", "Child's Pose (sec)"}


def test_every_planned_move_has_a_starter_note():
    assert [ex for items in plan.ROUTINES.values() for ex, _s, _r in items if not starter_note(ex)] == []


def test_new_plan_replaces_old_one_and_keeps_history():
    """A save with the older plan gets the new routines once; logged sets and own routines stay."""
    from life_up.db.models import AppFlag

    game = make_game()
    row = game.lifting.add_exercise("Chest-Supported DB Row")
    bench = game.lifting.add_exercise("Barbell Bench Press")
    game.lifting.save_routine("Push A", [(bench, 4, 8)])
    game.lifting.save_routine("Pull A", [(row, 3, 10)])
    game.lifting.save_routine("My arms", [(bench, 1, 5)])
    with game._sessions.begin() as s:
        s.add_all([AppFlag(key="plan_v1", value="loaded"), AppFlag(key="plan_v2", value="loaded")])
    game.lifting.finish("Pull A", datetime(2026, 12, 14, 9), datetime(2026, 12, 14, 10), [(row, 1, 30, 10)])

    assert game.lifting.ensure_plan() is True
    routines = game.lifting.routines()
    assert sorted(r.name for r in routines) == sorted([*plan.ROUTINES, "My arms"])
    for r in routines:
        if r.name in plan.ROUTINES:
            assert tuple((i.exercise, i.sets, i.reps) for i in r.items) == plan.ROUTINES[r.name]
    assert game.lifting.last_sets(row) == [(30, 10)]
    assert game.lifting.ensure_plan() is False


def test_cardio_routine_saves_cardio_workout():
    game = make_game()
    game.lifting.ensure_plan()
    lc = next(r for r in game.lifting.routines() if r.name == "Long Cardio")
    start = datetime(2026, 12, 14, 9)
    report = game.lifting.finish(
        "Long Cardio", start, datetime(2026, 12, 14, 10), [(lc.items[0].exercise_id, 1, 0, 40)]
    )
    w = game.fitness.workouts(start.date(), start.date())[0]
    assert (w.id, w.kind) == (report.workout_id, "cardio")
