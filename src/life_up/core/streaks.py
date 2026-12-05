"""The n - 1 streak rule.

A day counts if you finish all your daily todos except one.
With a single daily todo you still have to do it (minimum 1).
"""


def required_dailies(n_total: int) -> int:
    """How many daily todos you must finish for the day to count."""
    if n_total <= 0:
        return 0
    return max(1, n_total - 1)


def day_passes(n_done: int, n_total: int) -> bool:
    return n_done >= required_dailies(n_total)


def current_streak(day_results: list[bool]) -> int:
    """Length of the run of passed days at the end of the list.

    `day_results` is ordered oldest to newest. Days with no daily todos
    should be left out by the caller, so they neither extend nor break it.
    """
    streak = 0
    for passed in reversed(day_results):
        if not passed:
            break
        streak += 1
    return streak


def longest_streak(day_results: list[bool]) -> int:
    best = run = 0
    for passed in day_results:
        run = run + 1 if passed else 0
        best = max(best, run)
    return best
