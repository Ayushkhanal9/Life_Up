"""Opening the SQLite file and creating tables + views."""

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, text

from life_up.db.models import Base

# Hand-written SQL views. Handy for the Stats screen and for Tableau / Power BI.
VIEWS = {
    "v_daily_xp": """
        SELECT for_date AS day,
               SUM(CASE WHEN source != 'penalty' THEN amount ELSE 0 END) AS xp_gained,
               SUM(CASE WHEN source = 'penalty' THEN -amount ELSE 0 END) AS xp_lost,
               SUM(amount) AS xp_net
        FROM xp_events
        GROUP BY for_date
    """,
    "v_quest_progress": """
        SELECT q.id, q.title, q.status, q.difficulty,
               COUNT(t.id) AS steps,
               COUNT(c.id) AS steps_done
        FROM quests q
        LEFT JOIN tasks t ON t.quest_id = q.id AND t.kind = 'todo'
        LEFT JOIN completions c ON c.task_id = t.id
        GROUP BY q.id
    """,
    # Hours per skill per week (weeks start on Monday).
    "v_skill_weeks": """
        SELECT date(e.day, 'weekday 0', '-6 days') AS week_start,
               k.name AS skill,
               COUNT(*) AS sessions,
               ROUND(SUM(e.minutes) / 60.0, 2) AS hours
        FROM skill_events e
        JOIN skills k ON k.id = e.skill_id
        GROUP BY week_start, k.id
    """,
}


def default_db_path() -> Path:
    """~/.life_up/life_up.db, unless LIFE_UP_DB points somewhere else."""
    custom = os.environ.get("LIFE_UP_DB")
    if custom:
        return Path(custom)
    return Path.home() / ".life_up" / "life_up.db"


def make_engine(path: Path | str | None = None) -> Engine:
    """Create the engine and make sure every table and view exists.

    Pass ":memory:" for a throwaway database (used by the tests).
    """
    if path == ":memory:":
        url = "sqlite://"
    else:
        path = Path(path) if path else default_db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{path}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        for name, sql in VIEWS.items():
            conn.execute(text(f"DROP VIEW IF EXISTS {name}"))
            conn.execute(text(f"CREATE VIEW {name} AS {sql}"))
    return engine
