from life_up.core.garden import garden


def test_new_player_has_a_seed():
    g = garden(0)
    assert (g.stage, g.grown, g.session, g.name) == (0, 0, 1, "Seed")


def test_each_session_grows_the_plant():
    assert [garden(n).stage for n in range(1, 4)] == [1, 2, 3]
    assert [garden(n).session for n in range(4)] == [1, 2, 3, 4]


def test_fourth_session_blooms_until_next_session_starts():
    g = garden(4)
    assert (g.stage, g.grown, g.session) == (4, 1, 1)
    assert garden(4, focusing=True).stage == 0  # new seed goes in the pot
    assert garden(5).stage == 1


def test_sunflowers_keep_counting():
    assert garden(11).grown == 2
    assert garden(12).grown == 3 and garden(12).stage == 4
