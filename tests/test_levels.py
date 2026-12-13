import pytest

from life_up.core.levels import (
    level_from_total_xp,
    rank_for_level,
    stage_for_level,
    total_xp_for_level,
    xp_to_next,
)


def test_xp_curve():
    assert xp_to_next(1) == 100
    assert xp_to_next(5) == 1118
    assert xp_to_next(10) == 3162


def test_level_one_needs_nothing():
    assert total_xp_for_level(1) == 0
    assert total_xp_for_level(2) == 100


def test_zero_xp_is_level_one():
    info = level_from_total_xp(0)
    assert (info.level, info.xp_into_level, info.xp_needed) == (1, 0, 100)


def test_negative_xp_is_floored():
    assert level_from_total_xp(-50).level == 1


@pytest.mark.parametrize("level", [2, 5, 10, 20, 50])
def test_exact_thresholds(level):
    total = total_xp_for_level(level)
    assert level_from_total_xp(total).level == level
    assert level_from_total_xp(total - 1).level == level - 1


def test_progress_halfway():
    assert level_from_total_xp(50).progress == 0.5


def test_huge_xp_caps_out():
    assert level_from_total_xp(10**12).level == 999


@pytest.mark.parametrize(
    "level,rank",
    [(1, "Bronze"), (9, "Bronze"), (10, "Silver"), (20, "Gold"), (49, "Diamond"), (50, "Mythic")],
)
def test_ranks(level, rank):
    assert rank_for_level(level) == rank


@pytest.mark.parametrize(
    "level,stage", [(1, 1), (9, 1), (10, 2), (20, 3), (30, 4), (39, 4), (40, 5), (50, 6), (99, 6)]
)
def test_stages(level, stage):
    assert stage_for_level(level) == stage


def test_stages_match_ranks():
    """Every rank-up is also a hero evolution (v1.6)."""
    from life_up.core.levels import RANKS, STAGES

    assert [start for _n, start in STAGES] == [start for _n, start in RANKS]
