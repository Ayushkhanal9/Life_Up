"""Character stats (v1.3): rules, the stats ledger, Focus sessions and the weekly workout rule."""

from datetime import datetime, timedelta

import pytest

from life_up.core import stats as rules
from life_up.db.database import make_engine
from life_up.db.game import Game


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 1, 9, 0)  # a Tuesday

    def __call__(self):
        return self.now

    def next_day(self, days=1):
        self.now += timedelta(days=days)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def game(clock):
    g = Game(make_engine(":memory:"), clock=clock)
    g.create_character("Ayush")
    return g


# ---------- pure rules ----------


def test_gains_shrink_as_a_stat_grows():
    assert rules.gain(10) == pytest.approx(0.1)
    assert rules.gain(20) == pytest.approx(0.05)
    assert rules.capped_gain(10, 0.25) == pytest.approx(0.05)  # only 0.05 left of today's 0.3
    assert rules.capped_gain(10, 0.3) == 0


def test_decay_only_after_a_week_and_never_below_ten():
    assert rules.decay(12, 7) == 0
    assert rules.decay(12, 8) == pytest.approx(0.05)
    assert rules.decay(10.02, 30) == pytest.approx(0.02)
    assert rules.decay(10, 30) == 0


def test_mastery_titles_follow_the_value():
    assert rules.mastery("STR", 10).title == "Dad Bod"
    m = rules.mastery("STR", 12)
    assert (m.title, m.next_title, m.progress) == ("Slim", "Fit", pytest.approx(0.5))
    assert rules.mastery("INT", 16.2).title == "Scholar"
    top = rules.mastery("END", 30)
    assert (top.title, top.next_title, top.progress) == ("Iron Lungs", None, 1.0)


# ---------- the stats ledger ----------


def test_workouts_raise_str_and_end(game):
    game.fitness.add_workout("Push day", "lifting", 45)
    game.fitness.add_workout("Run", "cardio", 30)
    game.fitness.add_workout("Yoga", "other", 30)  # "other" moves no stat
    v = game.stats.values()
    assert (v["STR"], v["END"], v["INT"], v["DIS"]) == (10.1, 10.1, 10.0, 10.0)


def test_deleting_a_workout_takes_its_stat_back(game):
    w = game.fitness.add_workout("Push day", "lifting", 45)
    game.fitness.delete_workout(w)
    assert game.stats.values()["STR"] == 10.0


def test_daily_cap(game):
    for _ in range(5):
        game.fitness.add_workout("Lift", "lifting", 20)
    assert game.stats.values()["STR"] == pytest.approx(10.3, abs=0.001)


def test_sync_twice_changes_nothing(game):
    game.fitness.add_workout("Lift", "lifting", 20)
    before = game.stats.values()
    game.stats.sync()
    game.stats.sync()
    assert game.stats.values() == before


def test_focus_session_gives_xp_and_int(game, clock):
    xp = game.complete_focus(clock.now - timedelta(minutes=25), 25, "Learn pandas")
    assert xp == 10 and game.total_xp() == 10
    assert game.stats.values()["INT"] == 10.1
    game.abandon_focus(clock.now, 7, "gave up")
    assert game.total_xp() == 10 and game.stats.focus_count() == 1


def test_passed_day_adds_discipline(game, clock):
    d = game.add_daily("Read")
    game.complete_task(d)
    clock.next_day()
    game.process_past_days()
    assert game.stats.values()["DIS"] == 10.1


def test_idle_stat_slips_back_toward_ten(game, clock):
    for day in range(3):
        game.fitness.add_workout("Lift", "lifting", 30, start=clock.now)
        clock.next_day()
    strength = game.stats.values()["STR"]
    assert strength == pytest.approx(10.3, abs=0.01)
    clock.next_day(10)
    game.process_past_days()
    after = game.stats.values()["STR"]
    assert 10.0 <= after < strength


# ---------- weekly workout rule ----------


def test_fewer_than_three_workouts_costs_xp(game, clock):
    for _ in range(10):  # 100 XP to lose from
        game.complete_task(game.add_todo("seed", "easy"))
    # Hero made Tue Dec 1, so the first full week is Mon Dec 7 - Sun Dec 13.
    clock.now = datetime(2026, 12, 8, 9)
    game.fitness.add_workout("Run", "cardio", 30, start=clock.now)
    clock.now = datetime(2026, 12, 14, 9)
    report = game.process_past_days()
    assert report.workouts_lost == 40  # 1 workout, 2 missing x 20
    assert game.process_past_days().workouts_lost == 0  # charged once
