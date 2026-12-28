from datetime import datetime

import pytest
from sqlalchemy import text

from life_up.core import skills as rules
from life_up.core.skills import skill_level
from life_up.db.database import make_engine
from life_up.db.game import Game


@pytest.fixture
def game():
    g = Game(make_engine(":memory:"), clock=lambda: datetime(2026, 12, 28, 9, 0))
    g.create_character("Ayush")
    g.skills.ensure_plan()
    return g


def skill(game, name):
    return next(k for k in game.skills.all() if k.name == name)


def study(game, name, sessions):
    k = skill(game, name)
    for _ in range(sessions):
        game.complete_focus(datetime(2026, 12, 28, 9, 0), 25, skill_id=k.id)


@pytest.mark.parametrize(
    ("hours", "starred", "name"),
    [
        (0, False, "Novice"),
        (4.9, False, "Novice"),
        (5, False, "Beginner I"),
        (24.9, False, "Beginner III"),
        (25, False, "Intermediate I"),
        (50, True, "Advanced I"),
        (150, True, "Expert I"),
        (500, True, "Master I"),
        (1000, True, "Grandmaster"),
    ],
)
def test_titles(hours, starred, name):
    assert skill_level(hours * 60, starred).name == name


def test_hours_alone_stop_before_advanced():
    lv = skill_level(400 * 60)
    assert (lv.name, lv.next_title, lv.blocked, lv.progress) == ("Intermediate III", "Advanced", True, 1.0)
    assert skill_level(400 * 60, starred=True).title == "Expert"


def test_star_alone_gives_no_title():
    assert skill_level(60, starred=True).name == "Novice"


def test_proof_rule_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(rules, "PROOF_FROM", None)
    assert skill_level(1000 * 60).title == "Grandmaster"
    assert not skill_level(30 * 60).needs_proof


def test_plan_loads_once_and_hidden_skills_stay_hidden(game):
    names = [k.name for k in game.skills.all()]
    assert len(names) == 20 and names[:3] == ["Shell & Git", "Python", "SQL"]
    game.skills.archive(skill(game, "Cloud").id)
    assert game.skills.ensure_plan() is False
    assert "Cloud" not in [k.name for k in game.skills.all()]


def test_focus_feeds_skill_xp_and_int(game):
    int_before = game.stats.values()["INT"]
    study(game, "Python", 12)
    assert skill(game, "Python").level.name == "Beginner I"
    assert skill(game, "SQL").minutes == 0  # one session, one skill
    assert game.total_xp() == 120
    assert game.stats.values()["INT"] > int_before
    assert game.recent_events(1)[0].note == "Focus: Python"
    assert game.skills.last_used() == skill(game, "Python").id


def test_focus_without_a_skill_or_given_up(game):
    game.complete_focus(datetime(2026, 12, 28, 9, 0), 25)
    game.abandon_focus(datetime(2026, 12, 28, 9, 0), 20, "Python")
    assert all(k.minutes == 0 for k in game.skills.all())


def test_proof_quest_earns_the_star(game):
    k = skill(game, "Python")
    qid = game.skills.start_proof(k.id)
    assert game.skills.start_proof(k.id) == qid  # tapping twice doesn't make two
    assert game.skills.for_quest(qid).name == "Python"
    steps = game.todos(quest_id=qid)
    assert len(steps) == 3
    for step in steps:
        game.complete_task(step.id)
    assert not skill(game, "Python").starred
    game.complete_quest(qid)
    assert skill(game, "Python").starred


def test_finishing_early_gives_no_star_and_can_be_retried(game):
    k = skill(game, "Python")
    qid = game.skills.start_proof(k.id)
    game.complete_quest(qid)
    assert not skill(game, "Python").starred
    assert game.skills.start_proof(k.id) != qid


def test_own_skill(game):
    kid = game.skills.add("  Power   BI ")
    assert game.skills.add("power bi") == kid
    assert game.skills.all()[-1].name == "Power BI"
    with pytest.raises(ValueError):
        game.skills.start_proof(kid)
    game.skills.start_proof(kid, "Sales dashboard")
    assert skill(game, "Power BI").proof_title == "Sales dashboard"
    game.skills.archive(kid)
    assert game.skills.add("Power BI") == kid  # comes back with its hours


def test_weekly_view(game):
    study(game, "SQL", 3)
    with game._sessions() as s:
        rows = s.execute(text("SELECT week_start, skill, sessions, hours FROM v_skill_weeks")).all()
    assert [tuple(r) for r in rows] == [("2026-12-28", "SQL", 3, 1.25)]


def test_old_save_file_opens(tmp_path):
    """A save from before skills existed gets the new tables and keeps its data."""
    path = tmp_path / "old.db"
    engine = make_engine(path)
    Game(engine).create_character("Ayush")
    with engine.begin() as c:
        c.execute(text("DROP VIEW v_skill_weeks"))
        for table in ("skill_checks", "skill_credits", "skill_events", "skill_quests", "skills"):
            c.execute(text(f"DROP TABLE {table}"))
    g = Game(make_engine(path))
    assert g.skills.ensure_plan() and g.player_name() == "Ayush"
