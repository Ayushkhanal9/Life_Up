"""The built-in training plan (v1.7): PT block, Push/Pull A/B routines, loaded once."""

from datetime import datetime

from life_up.core import plan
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
    batched = [n for names in plan.ROUTINE_BATCHES.values() for n in names]
    assert sorted(batched) == sorted(plan.ROUTINES)
    for _text, routine in plan.WEEK:
        assert routine is None or routine in plan.ROUTINES


def test_ensure_plan_loads_once_and_respects_deletes():
    game = make_game()
    assert game.lifting.ensure_plan() is True
    names = {r.name for r in game.lifting.routines()}
    assert names == {"Push A", "Pull A", "Push B", "Pull B", "Conditioning", "Long Cardio"}
    push_a = next(r for r in game.lifting.routines() if r.name == "Push A")
    first = push_a.items[0]
    assert (first.exercise, first.sets, first.reps) == ("Barbell Bench Press", 4, 8)
    # Chest Press is the existing starter exercise, not a duplicate.
    assert sum(1 for _i, n in game.lifting.exercises() if n.lower() == "chest press") == 1

    game.lifting.delete_routine(push_a.id)
    assert game.lifting.ensure_plan() is False
    assert "Push A" not in {r.name for r in game.lifting.routines()}


def test_ensure_plan_keeps_existing_routine_with_same_name():
    game = make_game()
    ex = game.lifting.add_exercise("Chest Press")
    game.lifting.save_routine("Push A", [(ex, 3, 8)])
    game.lifting.ensure_plan()
    push_a = [r for r in game.lifting.routines() if r.name == "Push A"]
    assert len(push_a) == 1 and len(push_a[0].items) == 1


def test_new_batch_reaches_old_saves():
    """A save that loaded plan_v1 earlier gets the v2 routines and Pull A's bike finisher once."""
    from life_up.db.models import AppFlag

    game = make_game()
    ex = game.lifting.add_exercise("Lat Pulldown")
    game.lifting.save_routine("Pull A", [(ex, 4, 10)])  # an old Pull A without the finisher
    with game._sessions.begin() as s:
        s.add(AppFlag(key="plan_v1", value="loaded"))
    assert game.lifting.ensure_plan() is True
    routines = {r.name: r for r in game.lifting.routines()}
    assert set(routines) == {"Pull A", "Conditioning", "Long Cardio"}
    assert [i.exercise for i in routines["Pull A"].items] == ["Lat Pulldown", "Steady Bike (min)"]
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
