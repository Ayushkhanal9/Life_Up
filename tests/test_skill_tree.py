from datetime import datetime

import pytest
from sqlalchemy import delete

from life_up.core import skill_tree as tree
from life_up.core.skill_lists import SKILL_LISTS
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


def everything(role):
    """Exactly what a role needs, as learned keys."""
    return {k: frozenset(tree.needed_keys(k, level)) for k, level in role.needs.items()}


def test_every_skill_and_role_is_on_the_tree():
    skills = set(tree.ALL_SKILLS)
    assert len(skills) == 20 and len(tree.ROLES) == 11
    assert set(tree.PARENT) == skills - {"Interviewing"}
    assert set(tree.POS) == skills | set(tree.ROLE_BY_NAME)
    for role in tree.ROLES:
        assert role.grows_from in role.needs and "Interviewing" in role.needs
        assert set(role.needs) <= skills


def test_every_skill_has_a_checklist():
    assert set(SKILL_LISTS) == set(tree.ALL_SKILLS)
    assert sum(len(x.basics) + len(x.rest) + 1 for x in SKILL_LISTS.values()) == 244
    for lists in SKILL_LISTS.values():
        assert lists.basics and lists.rest and lists.project and lists.about
        assert all(k[0] == "b" for k in lists.basics) and all(k[0] == "r" for k in lists.rest)


def test_levels_add_up():
    b, w, c = (tree.needed_keys("Python", n) for n in (tree.BASICS, tree.WHOLE, tree.COMPLETE))
    assert b < w < c and c - w == {tree.PROJECT}


def test_every_line_has_its_own_dot_on_the_wheel():
    for name, lists in SKILL_LISTS.items():
        spots = tree.orbits(name)
        assert set(spots) == {*lists.basics, *lists.rest, tree.PROJECT}
        assert len(set(spots.values())) == len(spots)
        assert {spots[k][0] for k in lists.basics} == {1} and {spots[k][0] for k in lists.rest} == {2}


def test_depth_counts_steps_from_start():
    assert [tree.depth(k) for k in ("Shell & Git", "Python", "SQL", "APIs", "AI Apps")] == [1, 2, 3, 4, 5]


def test_only_what_the_role_needs_counts():
    assert tree.role_progress(FDE, {}).total == 77
    extra = {"Shell & Git": frozenset({"b1", "r1", "r2"}), "Security": frozenset({"b1"})}
    p = tree.role_progress(FDE, extra)
    assert p.learned == 1 and p.parts["Shell & Git"] == (1, 5) and not p.reached


@pytest.mark.parametrize("role", tree.ROLES, ids=lambda r: r.name)
def test_role_is_reached_with_everything_and_not_one_less(role):
    have = everything(role)
    assert tree.role_progress(role, have).reached
    have[role.grows_from] -= {"b1"}
    assert not tree.role_progress(role, have).reached


def test_ticks_are_saved_and_can_be_undone(game):
    k = skill(game, "Python")
    game.skills.set_learned(k.id, "b1", True)
    game.skills.set_learned(k.id, "b1", True)
    assert skill(game, "Python").learned == {"b1"} and skill(game, "Python").started
    assert game.skills.roles()["Data Analyst"].learned == 1
    assert skill(game, "Python").minutes == 0 and game.total_xp() == 0
    game.skills.set_learned(k.id, "b1", False)
    assert not skill(game, "Python").learned


def test_the_project_is_earned_not_ticked(game):
    k = skill(game, "Python")
    for bad in (tree.PROJECT, "r99"):
        with pytest.raises(ValueError):
            game.skills.set_learned(k.id, bad, True)
    qid = game.skills.start_proof(k.id)
    for step in game.todos(quest_id=qid):
        game.complete_task(step.id)
    game.complete_quest(qid)
    assert tree.PROJECT in skill(game, "Python").learned


def test_v21_names_change_and_keep_their_hours(game):
    with game._sessions.begin() as s:
        s.delete(s.get(AppFlag, "skill_names_v2"))
        row = s.get(Skill, skill(game, "Computer Networks").id)
        row.name = "Networking"
        old_id = row.id
    game.complete_focus(datetime(2026, 12, 28, 9, 0), 25, skill_id=old_id)
    assert game.skills.ensure_plan() is False
    assert skill(game, "Computer Networks").id == old_id
    assert skill(game, "Computer Networks").minutes == 25


def test_old_save_gets_only_the_new_skills(game):
    """A v2.0 save: nine skills, one hidden, one skill added by hand."""
    new = [p.name for p in tree.NEW_SKILLS]
    with game._sessions.begin() as s:
        s.execute(delete(Skill).where(Skill.name.in_(new)))
        s.delete(s.get(AppFlag, "skill_tree_v1"))
        s.delete(s.get(AppFlag, "skill_names_v2"))
    game.skills.archive(skill(game, "Cloud").id)
    mine = game.skills.add("networking")
    assert game.skills.ensure_plan() is True
    names = [k.name for k in game.skills.all()]
    assert len(names) == 19 and "Cloud" not in names
    assert skill(game, "Computer Networks").id == mine and skill(game, "Computer Networks").topics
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
    assert game.skills.roles()["IT Specialist"].learned == 0  # hours never complete a job
    assert game.total_xp() == 0  # hours only, no XP
    game.skills.set_head_start(k.id, False)
    assert skill(game, "IT Support").minutes == 0
