from datetime import datetime

import pytest
from sqlalchemy import delete

from life_up.core import skill_tree as tree
from life_up.core.skills import TITLES
from life_up.db.database import make_engine
from life_up.db.game import Game
from life_up.db.models import AppFlag, Skill

FDE = tree.ROLE_BY_NAME["Forward Deployed Engineer"]


@pytest.fixture
def game():
    g = Game(make_engine(":memory:"), clock=lambda: datetime(2026, 12, 28, 9, 0))
    g.create_character("Ayush")
    g.skills.ensure_plan()
    return g


def skill(game, name):
    return next(k for k in game.skills.all() if k.name == name)


def test_every_skill_and_role_is_on_the_tree():
    skills = set(tree.ALL_SKILLS)
    assert len(skills) == 20 and len(tree.ROLES) == 11
    assert set(tree.PARENT) == skills - {"Interviewing"}
    assert set(tree.POS) == skills | set(tree.ROLE_BY_NAME)
    titles = {name for _, name in TITLES}
    for role in tree.ROLES:
        assert role.grows_from in role.needs
        assert set(role.needs) <= skills and set(role.needs.values()) <= titles


@pytest.mark.parametrize(
    ("role", "hours"),
    [
        ("IT Specialist", 60),
        ("Security Analyst", 65),
        ("AI Adoption Specialist", 35),
        ("Data Analyst", 85),
        ("Business Analyst", 50),
        ("Data Engineer", 115),
        ("Software Engineer", 140),
        ("Cloud Engineer", 115),
        ("AI Engineer", 125),
        ("Solutions Engineer", 95),
        ("Forward Deployed Engineer", 190),
    ],
)
def test_role_hours_match_the_handoff(role, hours):
    assert tree.role_progress(tree.ROLE_BY_NAME[role], {}, set()).total == hours


def test_hours_past_the_target_do_not_count():
    p = tree.role_progress(FDE, {"Python": 100 * 60}, set())
    assert p.hours == 25 and "Python" not in p.missing and not p.reached


def test_role_needs_titles_and_stars():
    enough = {name: tree.HOURS[title] * 60 for name, title in FDE.needs.items()}
    p = tree.role_progress(FDE, enough, set())
    assert p.progress == 1 and not p.reached  # Advanced skills still need their stars
    assert set(p.missing) == {"AI Apps", "Customer Work"}
    assert tree.role_progress(FDE, enough, {"AI Apps", "Customer Work"}).reached


def test_last_skill_needs_its_star_even_below_advanced():
    role = tree.ROLE_BY_NAME["Data Analyst"]
    enough = {name: tree.HOURS[title] * 60 for name, title in role.needs.items()}
    p = tree.role_progress(role, enough, set())
    assert not p.missing and p.needs_star and not p.reached
    assert tree.role_progress(role, enough, {"Dashboards"}).reached


def test_old_save_gets_only_the_new_skills(game):
    """A v2.0 save: nine skills, one hidden, one skill added by hand."""
    new = [p.name for p in tree.NEW_SKILLS]
    with game._sessions.begin() as s:
        s.execute(delete(Skill).where(Skill.name.in_(new)))
        s.delete(s.get(AppFlag, "skill_tree_v1"))
    game.skills.archive(skill(game, "Cloud").id)
    mine = game.skills.add("networking")
    assert game.skills.ensure_plan() is True
    names = [k.name for k in game.skills.all()]
    assert len(names) == 19 and "Cloud" not in names
    assert skill(game, "Networking").id == mine and skill(game, "Networking").topics
    assert game.skills.ensure_plan() is False


def test_new_skill_can_start_its_proof(game):
    qid = game.skills.start_proof(skill(game, "Dashboards").id)
    assert game.skills.for_quest(qid).proof_title == "Ticket desk dashboard"
    assert len(game.todos(quest_id=qid)) == 3


def test_head_start_counts_once_and_can_be_undone(game):
    k = skill(game, "IT Support")
    game.skills.set_head_start(k.id, True)
    game.skills.set_head_start(k.id, True)
    assert skill(game, "IT Support").level.name == "Intermediate I"
    assert game.skills.roles()["IT Specialist"].hours == 25
    assert game.total_xp() == 0  # hours only, no XP
    game.skills.set_head_start(k.id, False)
    assert skill(game, "IT Support").minutes == 0
