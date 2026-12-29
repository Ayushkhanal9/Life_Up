from datetime import datetime

from life_up.core import focus_alerts as fa


def test_clock_format():
    assert fa.clock(datetime(2026, 12, 29, 15, 5)) == "3:05 PM"
    assert fa.clock(datetime(2026, 12, 29, 0, 30)) == "12:30 AM"
    assert fa.clock(datetime(2026, 12, 29, 12, 0)) == "12:00 PM"


def test_focus_running_names_the_skill():
    title, body = fa.focus_running(datetime(2026, 12, 29, 9, 25), 2, "SQL")
    assert title == "🌻 Focusing: SQL"
    assert body == "Session 2 of 4 · ends at 9:25 AM"
    assert fa.focus_running(datetime(2026, 12, 29, 9, 25), 1, None)[0] == "🌻 Focusing: Focus"


def test_focus_done_tells_the_plant_stage():
    assert "Sprout" in fa.focus_done(1, 5)[1]
    assert "Bud" in fa.focus_done(3, 5)[1]
    title, body = fa.focus_done(4, 15)
    assert "bloomed" in title and "15 min" in body


def test_break_texts():
    assert fa.break_running(datetime(2026, 12, 29, 14, 50), 5) == ("☕ 5 min break", "Back at 2:50 PM")
    assert "session 3 of 4" in fa.break_done(3)[1]
