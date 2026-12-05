"""XP lost for missed daily todos and for letting a streak slide."""

from dataclasses import dataclass

from life_up.core.streaks import day_passes

MISSED_DAILY_PENALTY = 5  # half a daily's base reward
DECAY_START = 10
DECAY_GROWTH = 1.5
DECAY_CAP = 100


def missed_daily_penalty(n_done: int, n_total: int) -> int:
    """XP lost for the dailies not done (returned as a positive number)."""
    return max(0, n_total - n_done) * MISSED_DAILY_PENALTY


def decay_for_day(failed_days_in_row: int) -> int:
    """Extra drain once a streak has broken.

    The first failed day only costs the missed-daily penalty. From the
    second failed day in a row the drain kicks in: 10, 15, 23, 34 ...
    capped at 100 a day. Passing a day resets the count.
    """
    if failed_days_in_row < 2:
        return 0
    k = failed_days_in_row - 1  # 1 on the second failed day
    raw = DECAY_START * DECAY_GROWTH ** (k - 1)
    return min(DECAY_CAP, int(raw + 0.5))  # round half up: 22.5 -> 23


@dataclass(frozen=True)
class DayResult:
    passed: bool
    failed_days_in_row: int  # 0 if this day passed
    missed_penalty: int
    decay: int

    @property
    def total_penalty(self) -> int:
        return self.missed_penalty + self.decay


def judge_day(n_done: int, n_total: int, failed_before: int) -> DayResult:
    """Score one finished day.

    `failed_before` is how many days in a row had failed right before this one.
    """
    if day_passes(n_done, n_total):
        return DayResult(passed=True, failed_days_in_row=0, missed_penalty=0, decay=0)
    failed = failed_before + 1
    return DayResult(
        passed=False,
        failed_days_in_row=failed,
        missed_penalty=missed_daily_penalty(n_done, n_total),
        decay=decay_for_day(failed),
    )


def apply_floor(current_total: int, change: int) -> int:
    """Shrink a negative change so total XP never drops below 0."""
    if change >= 0:
        return change
    return max(change, -current_total)
