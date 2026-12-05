from life_up.core.penalties import apply_floor, decay_for_day, judge_day, missed_daily_penalty
from life_up.core.rewards import daily_xp, quest_xp, todo_xp
from life_up.core.streaks import current_streak, day_passes, longest_streak, required_dailies


def test_rewards():
    assert daily_xp(0) == 10
    assert daily_xp(4) == 12
    assert daily_xp(100) == 15  # bonus capped at +50%
    assert todo_xp("hard") == 75
    assert quest_xp("hard") == 1000


def test_n_minus_one_rule():
    assert required_dailies(5) == 4
    assert required_dailies(1) == 1  # a single daily must be done
    assert required_dailies(0) == 0
    assert day_passes(4, 5)
    assert not day_passes(3, 5)
    assert not day_passes(0, 1)


def test_streaks():
    assert current_streak([True, False, True, True]) == 2
    assert current_streak([]) == 0
    assert longest_streak([True, True, True, False, True]) == 3


def test_missed_penalty():
    assert missed_daily_penalty(1, 4) == 15


def test_decay_ramp_and_cap():
    assert [decay_for_day(n) for n in range(1, 6)] == [0, 10, 15, 23, 34]
    assert decay_for_day(30) == 100


def test_judge_day():
    passed = judge_day(4, 5, failed_before=3)
    assert passed.passed and passed.total_penalty == 0 and passed.failed_days_in_row == 0
    failed = judge_day(0, 2, failed_before=1)
    assert not failed.passed
    assert failed.failed_days_in_row == 2
    assert failed.total_penalty == 10 + 10


def test_floor():
    assert apply_floor(30, -50) == -30
    assert apply_floor(30, -10) == -10
    assert apply_floor(0, 25) == 25
