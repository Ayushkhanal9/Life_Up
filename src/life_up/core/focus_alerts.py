"""Words for the Focus timer's iPhone notifications (v2.5).

Two notifications per phase:
  - "running": a quiet banner as soon as a focus session or break starts, so the
    lock screen shows what's going on and when it ends,
  - "done": scheduled for the end time, with a sound. iOS shows it even when the
    phone is locked or the app is closed.

Pure functions (no Flet), so they are easy to test.
"""

from datetime import datetime

from life_up.core.garden import SET_SIZE, garden


def clock(at: datetime) -> str:
    """3:05 PM style, without a leading zero."""
    return f"{at.hour % 12 or 12}:{at.minute:02d} {'AM' if at.hour < 12 else 'PM'}"


def focus_running(ends: datetime, session: int, skill: str | None) -> tuple[str, str]:
    what = skill or "Focus"
    return f"🌻 Focusing: {what}", f"Session {session} of {SET_SIZE} · ends at {clock(ends)}"


def focus_done(finished_after: int, break_min: int) -> tuple[str, str]:
    """`finished_after` = finished sessions counting the one that just ended."""
    g = garden(finished_after)
    if g.stage == SET_SIZE:
        return "🌻 Your sunflower bloomed!", f"+10 XP. Enjoy a {break_min} min break, you earned it."
    return "Focus done! +10 XP", f"Your sunflower grew to {g.name}. Take a {break_min} min break."


def break_running(ends: datetime, minutes: int) -> tuple[str, str]:
    return f"☕ {minutes} min break", f"Back at {clock(ends)}"


def break_done(next_session: int) -> tuple[str, str]:
    return "Break's over", f"Ready for session {next_session} of {SET_SIZE}? Open Life Up to start."
