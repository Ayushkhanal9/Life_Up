from datetime import datetime, timedelta

import pytest

from life_up.db.database import make_engine
from life_up.db.game import Game


class Clock:
    """A fake clock we can move forward."""

    def __init__(self):
        self.now = datetime(2026, 12, 1, 9, 0)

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


def test_new_player(game):
    st = game.status()
    assert (st.name, st.total_xp, st.level.level, st.rank, st.stage) == ("Ayush", 0, 1, "Bronze", 1)


def test_complete_and_undo_todo(game):
    tid = game.add_todo("Finish chapter 1", "hard")
    assert game.complete_task(tid) == 30
    assert game.complete_task(tid) == 0  # no double pay
    assert game.total_xp() == 30
    assert game.todos()[0].done
    assert game.undo_task(tid) == 30
    assert game.total_xp() == 0
    assert not game.todos()[0].done


def test_daily_resets_each_day(game, clock):
    d = game.add_daily("Read 10 pages")
    game.complete_task(d)
    assert game.dailies()[0].done
    clock.next_day()
    game.process_past_days()
    assert not game.dailies()[0].done


def test_quest_flow(game):
    q = game.add_quest("Learn Python basics", difficulty="medium")
    a = game.add_todo("Chapter 1", quest_id=q)
    game.add_todo("Chapter 2", quest_id=q)
    game.complete_task(a)
    quest = game.quests()[0]
    assert (quest.steps, quest.steps_done, quest.ready) == (2, 1, False)
    assert game.complete_quest(q) == 500
    assert game.quests() == []
    assert game.quests("done")[0].title == "Learn Python basics"


def test_streak_and_bonus(game, clock):
    dailies = [game.add_daily(f"D{i}") for i in range(3)]
    for _ in range(4):
        for d in dailies[:2]:  # n - 1 rule: 2 of 3 is enough
            game.complete_task(d)
        clock.next_day()
        assert game.process_past_days().xp_lost == 0
    st = game.status()
    assert st.streak == 4
    assert game.dailies()[0].xp == 12  # 10 * 1.20


def test_penalties_and_decay(game, clock):
    for _ in range(3):
        game.complete_task(game.add_todo("Seed XP", "hard"))  # 3 x 30 = 90 XP
    game.add_daily("A")
    game.add_daily("B")
    clock.next_day(3)  # app closed for 3 days
    report = game.process_past_days()
    # day 1: -10 missed; day 2: -10 missed -10 decay; day 3: -10 missed -15 decay
    assert report.days_checked == 3
    assert report.xp_lost == 55
    assert game.total_xp() == 35
    # idempotent: running again charges nothing
    assert game.process_past_days().xp_lost == 0


def test_xp_never_below_zero(game, clock):
    game.add_daily("A")
    clock.next_day(10)
    game.process_past_days()
    assert game.total_xp() == 0


def test_level_down(game, clock):
    for _ in range(9):
        t = game.add_todo("x", "easy")
        game.complete_task(t)  # 9 x 10 = 90 XP
    assert game.status().level.level == 1
    t = game.add_todo("y", "hard")
    game.complete_task(t)  # 120 XP -> level 2
    assert game.status().level.level == 2
    game.add_daily("A")
    clock.next_day(3)
    game.process_past_days()  # loses 5 + 15 + 20 = 40 XP -> 80 XP
    assert game.status().level.level == 1


def test_archived_daily_not_judged(game, clock):
    game.complete_task(game.add_todo("Seed XP", "hard"))
    d = game.add_daily("Old habit")
    clock.next_day()
    game.archive_task(d)
    clock.next_day(2)
    report = game.process_past_days()
    assert report.xp_lost == 5  # only the first day, before archiving
    assert game.dailies() == []


def test_daily_xp_view_and_export(game, tmp_path):
    t = game.add_todo("x", "medium")
    game.complete_task(t)
    days = game.daily_xp(7)
    assert len(days) == 7 and days[-1][1] == 20
    files = game.export_csv(tmp_path)
    assert (tmp_path / "xp_events.csv").read_text().count("\n") == 2
    assert len(files) == 18


def test_todos_tab_hides_quest_steps(game):
    qid = game.add_quest("Learn SQL")
    game.add_todo("Finish lessons", "easy", qid)
    game.add_todo("Fix app UI", "medium")
    assert [t.title for t in game.todos(standalone=True)] == ["Fix app UI"]
    assert [t.title for t in game.todos(quest_id=qid)] == ["Finish lessons"]
    assert len(game.todos()) == 2


def test_delete_todo_takes_back_its_xp(game):
    keep = game.add_todo("Keep me", "easy")
    oops = game.add_todo("Typo todo", "hard")
    game.complete_task(keep)
    game.complete_task(oops)
    assert game.status().total_xp == 40
    assert game.delete_task(oops) == 30
    assert game.status().total_xp == 10
    assert [t.title for t in game.todos()] == ["Keep me"]


def test_delete_daily_keeps_past_days_xp(game, clock):
    d = game.add_daily("Read")
    game.complete_task(d)
    clock.next_day()
    game.complete_task(d)
    before = game.status().total_xp
    taken = game.delete_task(d)
    assert taken > 0 and game.status().total_xp == before - taken
    assert game.dailies() == []


def test_settings_default_and_save(game):
    assert game.setting("focus_sound", "on") == "on"
    game.set_setting("focus_sound", "off")
    game.set_setting("focus_sound", "off")  # saving twice just overwrites
    assert game.setting("focus_sound", "on") == "off"
